// Cases sent to a human, most urgent first
db.decisions.find({ sent_to_human: true }).sort({ priority: 1 });

// One saved call: transcript, extracted JSON and outcome
db.calls.findOne({ visit_id: "V2" });
