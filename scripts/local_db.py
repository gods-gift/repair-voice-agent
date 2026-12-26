"""Run PostgreSQL and MongoDB from the local conda folder, without Docker.

python -m scripts.local_db start | stop"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN, DATA = ROOT / ".env_local/Library/bin", ROOT / ".local_db"
PG = DATA / "pg"


def run(*args, **kwargs):
    subprocess.run([str(a) for a in args], check=True, **kwargs)


def start():
    (DATA / "mongo").mkdir(parents=True, exist_ok=True)
    new = not PG.exists()
    if new:
        run(BIN / "initdb", "-D", PG, "-U", "repair", "-A", "trust", "-E", "UTF8", "--locale=C", stdout=subprocess.DEVNULL)
    run(BIN / "pg_ctl", "-D", PG, "-w", "-l", DATA / "pg.log", "-o", "-p 5433 -h 127.0.0.1", "start",
        stdout=subprocess.DEVNULL)
    if new:
        run(BIN / "createdb", "-h", "127.0.0.1", "-p", "5433", "-U", "repair", "repair")
    mongo = subprocess.Popen([str(BIN / "mongod"), "--dbpath", str(DATA / "mongo"), "--port", "27018",
                              "--bind_ip", "127.0.0.1", "--logpath", str(DATA / "mongo.log")],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    (DATA / "mongo.pid").write_text(str(mongo.pid))
    print("PostgreSQL on 5433, MongoDB on 27018")


def stop():
    from pymongo import MongoClient
    try:
        MongoClient("127.0.0.1", 27018, serverSelectionTimeoutMS=3000).admin.command("shutdown")
    except Exception:
        pass  # the server closes the connection while it shuts down
    run(BIN / "pg_ctl", "-D", PG, "-m", "fast", "stop", stdout=subprocess.DEVNULL)
    print("Stopped")


if __name__ == "__main__":
    {"start": start, "stop": stop}[sys.argv[1]]()
