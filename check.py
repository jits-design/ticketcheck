import os
import sys
import urllib.request

from playwright.sync_api import sync_playwright

URL = os.environ.get("PAGE_URL") or (
    "https://www.trail-events.eu/Dutch-Backyard-Ultra-Zeewolde-16-10-2027"
    "#/buyTickets/selectTickets?lang=en"
)
TICKET = "Last man standing"
UITVERKOCHT = ["sold out", "uitverkocht"]


def lees_status():
    """Open de ticketpagina en geef UITVERKOCHT of BESCHIKBAAR terug."""
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(URL, wait_until="domcontentloaded", timeout=60_000)
        # Alleen het bestelvenster telt, niet de rest van de eventpagina
        venster = page.get_by_role("dialog").filter(has_text=TICKET).first
        venster.wait_for(timeout=45_000)
        page.wait_for_timeout(4_000)  # geef de status tijd om te laden
        tekst = venster.inner_text().lower()
        browser.close()
    if any(woord in tekst for woord in UITVERKOCHT):
        return "UITVERKOCHT"
    return "BESCHIKBAAR"


def stuur_melding():
    """Stuur een pushmelding via ntfy."""
    server = os.environ.get("NTFY_SERVER", "https://ntfy.sh")
    verzoek = urllib.request.Request(
        f"{server}/{os.environ['NTFY_TOPIC']}",
        data="Er lijkt een ticket te zijn. Tik om te kopen!".encode(),
        headers={
            "Title": "Dutch Backyard Ultra Zeewolde",
            "Priority": "urgent",
            "Click": URL,
        },
    )
    urllib.request.urlopen(verzoek, timeout=30)


def main():
    for poging in (1, 2):
        try:
            status = lees_status()
            break
        except Exception as fout:
            print(f"Poging {poging} mislukt: {fout}")
    else:
        sys.exit("Status ONBEKEND: de pagina kon niet gelezen worden")

    print("Status:", status)
    if status == "BESCHIKBAAR":
        stuur_melding()
        print("Melding verstuurd")


main()
