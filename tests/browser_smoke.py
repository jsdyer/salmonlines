"""Exercise the Salmon Lines at a project subpath in Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
import csv
import os
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    screenshots = ROOT / "browser-checks"
    screenshots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        shutil.copytree(ROOT / "dist", Path(temporary) / "salmonlines")
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=temporary))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
                page = browser.new_page(viewport={"width": 1280, "height": 1000})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(f"http://127.0.0.1:{server.server_port}/salmonlines/")
                page.locator("#history").wait_for(state="visible")
                first = page.locator("#results button").first.inner_text()
                page.locator("#next-results").click()
                assert page.locator("#results button").first.inner_text() != first
                assert "46–90" in page.locator("#matches").inner_text()
                page.locator("#previous-results").click()
                assert page.locator("#results button").first.inner_text() == first
                page.evaluate("location.hash='series=missing&measure=missing&compare=missing&year=1880'")
                page.locator("#link-warning").wait_for()
                assert "default population" in page.locator("#link-warning").inner_text()
                page.evaluate("location.hash='series=47959-26&measure=legacy&period=all&year=1988'")
                page.wait_for_function("document.querySelector('#title').textContent.includes('Yorkson')")
                assert page.locator("#link-warning").is_hidden()
                assert page.locator("#survey-season").input_value() == "1988"
                page.evaluate("location.hash='series=46239-220&measure=adult&period=25'")
                page.wait_for_function("document.querySelector('#title').textContent.includes('Adams River')")
                assert "Adams River" in page.locator("#title").inner_text()
                assert "natural adult spawners" in page.locator("#river-reading").inner_text().lower()
                assert "fish in" in page.locator("#river-reading").inner_text()
                assert page.locator("#plot circle").count() > 0
                assert page.locator("#plot").bounding_box()["y"] < 650
                page.locator("#survey-season").fill("2012")
                assert page.locator("#season-rows dd").all_text_contents() == ["0", "0", "No estimate", "No estimate"]
                assert "year=2012" in page.url
                page.reload()
                page.locator("#history").wait_for(state="visible")
                assert page.locator("#survey-season").input_value() == "2012"
                page.locator("#survey-season").focus()
                page.keyboard.press("ArrowRight")
                assert page.locator("#season-label").inner_text() == "2013"
                page.set_viewport_size({"width": 360, "height": 800})
                page.goto(f"http://127.0.0.1:{server.server_port}/salmonlines/")
                page.locator("#history").wait_for(state="visible")
                plot_box = page.locator("#plot").bounding_box()
                assert plot_box["y"] + plot_box["height"] < 800, plot_box
                assert page.locator("#finder").bounding_box()["y"] > plot_box["y"] + plot_box["height"]
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.locator("#plot svg").click(position={"x": 1, "y": 15})
                assert page.locator("#survey-season").input_value() == page.locator("#survey-season").get_attribute("min")
                page.locator("#period").select_option("all")
                page.wait_for_function("document.querySelector('#survey-season').min === '1938'")
                page.locator("#river-picker").select_option("nathan")
                page.wait_for_function("document.querySelector('#title').textContent.includes('Nathan Creek')")
                page.set_viewport_size({"width": 1280, "height": 1000})
                page.locator('[data-preset="chilliwack"]').click()
                page.locator("#crossing-note").wait_for(state="visible")
                assert "latest published year" in page.locator("#crossing-years").inner_text()
                assert "#crossing-1474" in page.locator("#crossing-note a").get_attribute("href")
                assert "series=46982-62" in page.url
                page.locator('[data-preset="yorkson"]').click()
                page.wait_for_function("document.querySelector('#title').textContent.includes('Yorkson')")
                assert page.locator("#metric").input_value() == "legacy"
                page.locator("#survey-season").fill("1988")
                assert "No DFO survey row" in page.locator("#season-rows").inner_text()
                assert page.locator("#water").is_visible()
                waterway = "https://coolcode.ca/hiddenwater/#waterway=Yorkson+Creek"
                assert page.locator("#water").get_attribute("href") == waterway
                assert "reaches" in page.locator("#water").inner_text()
                root = f"http://127.0.0.1:{server.server_port}/salmonlines/"
                profile = browser.new_page()
                profile.goto(page.locator("#profile-url").evaluate("a => a.href"))
                mapped = profile.get_by_role("link", name="Explore mapped Yorkson Creek reaches in Hidden Water")
                assert mapped.get_attribute("href") == "/hiddenwater/#waterway=Yorkson+Creek"
                profile.goto(root + "series/46239-220/?year=1998#survey-strips")
                assert profile.locator("#survey-read-year").inner_text() == "1998"
                assert profile.locator(".strip-legacy .strip-value").inner_text() == "871,184"
                profile.locator("#survey-year").focus()
                profile.keyboard.press("ArrowRight")
                assert profile.locator("#survey-read-year").inner_text() == "1999"
                assert profile.locator(".strip-adult .strip-value").inner_text() == "314,416"
                assert profile.locator(".strip-legacy .strip-value").inner_text() == "No estimate"
                assert "year=1999" in profile.url
                profile.reload()
                assert profile.locator("#survey-year").input_value() == "1999"
                profile.goto(root + "series/47954-54281/#survey-strips")
                profile.set_viewport_size({"width": 360, "height": 800})
                profile.locator(".survey-strip svg").first.click(position={"x": 1, "y": 12})
                assert profile.locator("#survey-year").input_value() == "2015"
                assert profile.locator(".strip-adult .strip-value").inner_text() == "137"
                assert profile.evaluate("document.documentElement.scrollWidth <= innerWidth")
                profile.locator('#inspect-explorer').click()
                profile.wait_for_function("document.querySelector('#survey-season').value === '2015'")
                assert 'series=47954-54281' in profile.url and 'measure=adult' in profile.url
                profile.goto(root + 'series/47954-54281/')
                peak = profile.locator('.peak-note a')
                year = peak.inner_text().split()[-1]
                peak.click()
                profile.wait_for_function("y => document.querySelector('#survey-season').value === y", arg=year)
                assert "year=" + year in profile.url
                static = browser.new_page(java_script_enabled=False)
                static.goto(root)
                assert static.locator(".survey-strip svg").count() == 4
                assert "Adams River" in static.locator(".strips-place").inner_text()
                static.goto(root + "series/47954-54281/#survey-strips")
                assert static.locator(".strip-adult .strip-value").inner_text() == "191"
                assert static.locator(".survey-strip svg").count() == 4
                assert static.locator(".strips-control").is_hidden()
                static.goto(root + 'atlantic/')
                assert static.locator('.station').count() == 36
                static.close()
                coast = browser.new_page(viewport={'width':320,'height':800})
                coast.goto(root + 'atlantic/#site-6')
                coast.locator('#site-6[open]').wait_for()
                coast.locator('#region').select_option('Nova Scotia')
                assert coast.locator('.station:visible').count() == 2
                coast.locator('#river-name').fill('LaHave')
                assert coast.locator('.station:visible').count() == 1
                coast.locator('#choose a[href="#sandhill-river"]').click()
                coast.locator('#sandhill-river[open]').wait_for()
                assert '6,811' in coast.locator('#sandhill-river').inner_text()
                assert coast.evaluate('document.documentElement.scrollWidth <= innerWidth')
                coast.close()
                profile.close()
                page.locator("#compare-panel summary").click()
                page.locator("#compare-search").fill("Nathan Creek")
                page.locator("#compare").select_option("47988-31")
                page.wait_for_function("document.querySelectorAll('#legend .key').length === 2")
                assert page.locator("#season-rows > div").count() == 2
                assert "compare=47988-31" in page.url
                page.reload()
                page.wait_for_function("document.querySelectorAll('#legend .key').length === 2")
                page.locator("#records summary").click()
                assert page.locator("#table-body tr").count() > 25
                with page.expect_download() as exported:
                    page.locator("#export").click()
                assert exported.value.suggested_filename.endswith(".csv")
                with open(exported.value.path(), encoding="utf-8", newline="") as source:
                    rows = list(csv.DictReader(source))
                assert len(rows) == page.locator("#table-body tr").count()
                assert {row["population_id"] for row in rows} == {"47959", "47988"}
                absent = next(row for row in rows if row["population_id"] == "47959" and row["analysis_year"] == "1988")
                assert absent["estimate"] == "" and absent["source_row"] == "false"
                page.locator("#search").fill("not-a-real-waterbody")
                assert "No matching" in page.locator("#matches").inner_text()
                page.locator('[data-preset="adams"]').click()
                page.wait_for_function("document.querySelector('#title').textContent.includes('Adams River')")
                page.screenshot(path=str(screenshots / "desktop.png"), full_page=True)
                page.set_viewport_size({"width": 390, "height": 844})
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.screenshot(path=str(screenshots / "mobile.png"), full_page=True)
                root = f"http://127.0.0.1:{server.server_port}/salmonlines/"
                page.goto(root + "series/")
                page.get_by_role("link", name="Coho ·", exact=False).click()
                page.get_by_role("link", name="Chilliwack River (Chilliwack) Coho · 46982-62").click()
                assert "Chilliwack River" in page.locator(".profile-intro").inner_text()
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                series_link = page.locator('a[href*="#series=46982-62"]').first
                measure = parse_qs(urlsplit(series_link.get_attribute("href")).fragment)["measure"][0]
                series_link.click()
                page.locator("#history").wait_for(state="visible")
                assert page.locator("#metric").input_value() == measure
                assert "46982-62" in page.url and "Chilliwack" in page.locator("#title").inner_text()
                assert page.locator("#title").bounding_box()["y"] < 350
                page.locator("#profile-url").click()
                assert page.url == root + "series/46982-62/"
                page.goto(root + "rankings/#species=Sockeye")
                page.locator("#rank-controls").wait_for(state="visible")
                page.locator("#query").fill("46239-220")
                first = page.locator("#leaders li a").first
                first.wait_for()
                year = parse_qs(urlsplit(first.get_attribute("href")).fragment)["year"][0]
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.reload()
                page.locator("#rank-controls").wait_for(state="visible")
                assert page.locator("#query").input_value() == "46239-220"
                first.click()
                page.locator("#history").wait_for(state="visible")
                assert page.locator("#survey-season").input_value() == year
                page.locator("#records summary").click()
                page.locator("#row-sort").select_option("high")
                page.locator("#table-body button").first.click()
                page.locator("#river-reading button").first.click()
                assert page.locator("#survey-season").input_value() == year
                assert not errors, errors
                browser.close()
            print("Browser checks passed: river search, chart, comparison, deep link, export and mobile layout")
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
