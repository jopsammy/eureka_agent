#!/usr/bin/env python
"""Inspect eureka agent + sessions via apiServer (auth x-api-key). Read-only."""
import json, sys, urllib.request

BASE = "http://127.0.0.1:23584"
KEY = sys.argv[1] if len(sys.argv) > 1 else ""


def req(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(BASE + path, data=data, method=method,
                               headers={"x-api-key": KEY, "Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=20) as resp:
        return resp.status, json.loads(resp.read().decode())


def main():
    st, agents = req("GET", "/v1/agents?limit=100")
    print("agents status", st)
    slim = []
    for a in agents.get("agents", []):
        slim.append({"id": a.get("id"), "name": a.get("name"), "type": a.get("type"),
                     "model": a.get("model")})
    print(json.dumps(slim, ensure_ascii=False, indent=1))
    # pick eureka: name/type contains eureka, else the non builtin
    eureka = next((a for a in agents.get("agents", [])
                   if "eureka" in json.dumps(a, ensure_ascii=False).lower()), None)
    if not eureka:
        print("NO_EUREKA_AGENT")
        return
    print("EUREKA_AGENT", json.dumps({"id": eureka.get("id"), "name": eureka.get("name"),
                                      "type": eureka.get("type"), "model": eureka.get("model")}, ensure_ascii=False))
    st, sessions = req("GET", f"/v1/agents/{eureka['id']}/sessions?limit=10")
    data = sessions.get("data", sessions.get("sessions", []))
    print("sessions status", st, "count", len(data))
    for s in data:
        print("SESSION", json.dumps({"id": s.get("id"), "model": s.get("model"),
                                     "status": s.get("status"),
                                     "accessible_paths": s.get("accessible_paths")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
