#!/usr/bin/env python3
"""Bounded local authorization checks. Never print tokens or response bodies."""
import importlib.util
from pathlib import Path
s=importlib.util.spec_from_file_location("batch",Path(__file__).with_name("e2e-batch2.py"))
m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
env=m.api.env()
analyst=m.login(env)
viewer=m.login({"DEV_ANALYST_USERNAME":env["DEV_VIEWER_USERNAME"],"DEV_ANALYST_PASSWORD":env["DEV_VIEWER_PASSWORD"]})
def status(token,path,body=None):
 return m.api.api(token,path,body)[0]
checks={
 "invalid token rejected":status("invalid-token","/intelligence/areas")==401,
 "viewer cannot create area":status(viewer,"/areas",{"name":"release-check","geometry":m.api.polygon(72.9,19.12,72.901,19.121)})==403,
 "invalid geometry rejected":status(analyst,"/areas",{"name":"invalid","geometry":{"type":"Polygon","coordinates":[[[0,0],[1,1],[0,1],[1,0],[0,0]]]}}) in (400,422),
}
for label,passed in checks.items(): print(label,"PASS" if passed else "FAIL")
if not all(checks.values()): raise SystemExit(1)
