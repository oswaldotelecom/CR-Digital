#!/usr/bin/env python3
"""Captura real das respostas HTTP com Chromium/Playwright, após o benchmark."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright
from benchmark import ROUTES
p=argparse.ArgumentParser()
p.add_argument("--url",default="http://127.0.0.1:3300")
p.add_argument("--out",type=Path,required=True)
p.add_argument("--chromium",default="/usr/bin/chromium")
a=p.parse_args()
(a.out/"prints").mkdir(parents=True,exist_ok=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=a.chromium,headless=True)
    page=browser.new_page(viewport={"width":1440,"height":900},device_scale_factor=1)
    for name,path in ROUTES:
        response=page.goto(a.url+path,wait_until="load",timeout=120000)
        assert response and response.status==200,(name,response.status if response else None)
        page.screenshot(path=str(a.out/"prints"/f"{name}.png"))
        print(f"{name}: HTTP {response.status} {page.url}",flush=True)
    browser.close()
