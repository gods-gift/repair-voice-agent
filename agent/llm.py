"""Model calls: turn a spoken reply into JSON, and answer from the FAQ (RAG)."""
import json
from typing import Literal, Optional

from fastembed import TextEmbedding
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_ollama import ChatOllama
from pydantic import BaseModel, Field

from .config import OLLAMA_MODEL, ROOT


class Reply(BaseModel):
    """What one customer reply means."""
    intent: Literal["details", "question", "not_home", "cancel", "other"] = Field(
        description="question = asks us something; not_home = will be away; cancel = wants no visit; "
                    "details = gives problem, landmark or time")
    problem: Optional[str] = Field(description="What is wrong with the appliance, translated to English. null if not said")
    landmark: Optional[str] = Field(description="Place near the home, translated to English. null if not said")
    time_words: Optional[str] = Field(description="The words about when to come, copied exactly. null if no time or day is said")
    question: Optional[str] = Field(description="The customer's question in English. null if none")


class FaqAnswer(BaseModel):
    """An answer that must come from the FAQ."""
    found: bool = Field(description="true only if one FAQ entry directly answers this exact question")
    answer: Optional[str] = Field(description="One short sentence using only the FAQ entry. null if not found")


EXAMPLES = [
    ("TV screen is black, I stay behind the bus depot, 3 pm please",
     Reply(intent="details", problem="TV screen is black", landmark="behind the bus depot", time_words="3 pm", question=None)),
    ("पंखा आवाज़ कर रहा है, बड़े तालाब के पास, समय ठीक है",
     Reply(intent="details", problem="Fan is making noise", landmark="near the big pond", time_words="समय ठीक है", question=None)),
    ("शाम को कभी भी आ जाना",
     Reply(intent="details", problem=None, landmark=None, time_words="शाम को कभी भी", question=None)),
    ("क्या आप पार्ट्स लाते हैं?",
     Reply(intent="question", problem=None, landmark=None, time_words=None, question="Do you bring spare parts?")),
    ("कल मैं बाहर जा रहा हूँ",
     Reply(intent="not_home", problem=None, landmark=None, time_words=None, question=None)),
    ("Booking ki zaroorat nahi hai, rehne do",
     Reply(intent="cancel", problem=None, landmark=None, time_words=None, question=None)),
    ("Mixer motor is dead, please come on Friday instead",
     Reply(intent="details", problem="Mixer motor is dead", landmark=None, time_words="on Friday instead", question=None)),
]

SYSTEM = """You read one reply from a customer of an appliance repair service and fill in a form.
The reply is in Hindi, English or a mix. Always write the form in English.
For time_words, copy the customer's exact words about when we should come. Do not translate them.
Only write what the customer said. Never guess. Use null for anything not said."""

EXTRACT = ChatPromptTemplate.from_messages([
    SystemMessage(SYSTEM),
    *[m for text, form in EXAMPLES for m in (HumanMessage(text), AIMessage(form.model_dump_json()))],
    ("human", "{text}"),
])

ANSWER = ChatPromptTemplate.from_messages([
    ("system", """Answer the customer's question using only the FAQ entries below.
If no entry directly answers this exact question, set found to false. A price for a different
service is not an answer. Do not estimate.

FAQ entries:
{context}"""),
    ("human", "{question}"),
])


class LocalEmbeddings(Embeddings):
    """bge-small running on the CPU through fastembed."""

    def __init__(self):
        self.model = TextEmbedding("BAAI/bge-small-en-v1.5")

    def embed_documents(self, texts):
        return [v.tolist() for v in self.model.embed(texts)]

    def embed_query(self, text):
        return next(iter(self.model.query_embed(text))).tolist()


class Brain:
    """Holds the model and the FAQ index, so both load once."""

    def __init__(self, model=OLLAMA_MODEL):
        llm = ChatOllama(model=model, temperature=0, num_predict=300)
        self._extract = EXTRACT | llm.with_structured_output(Reply).with_retry(stop_after_attempt=2)
        self._answer = ANSWER | llm.with_structured_output(FaqAnswer).with_retry(stop_after_attempt=2)
        self.faq = InMemoryVectorStore(LocalEmbeddings())
        entries = json.loads((ROOT / "data/faq.json").read_text(encoding="utf-8"))
        self.faq.add_documents([Document(e["text"], id=e["id"]) for e in entries])

    def extract(self, text) -> Reply:
        return self._extract.invoke({"text": text})

    def answer(self, question):
        """Return (answer or None, ids of the FAQ entries that were retrieved)."""
        docs = self.faq.similarity_search(question, k=3)
        context = "\n".join(f"- {d.page_content}" for d in docs)
        result = self._answer.invoke({"question": question, "context": context})
        return (result.answer if result.found else None), [d.id for d in docs]
