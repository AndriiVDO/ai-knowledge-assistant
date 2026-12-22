"""Create the small, fictional sample PDF used by the example evaluation set."""

from pathlib import Path

import pymupdf

PAGES = [
    (
        "Safety instructions",
        "Read all safety instructions before using the Aurora coffee machine. "
        "Never immerse the machine, the power cord or the plug in water. "
        "Keep the appliance away from children under eight years of age. "
        "Always unplug the machine before cleaning and when it is not in use. "
        "Do not touch the steam wand while it is hot, because it can cause burns. "
        "Use only the original power cord supplied in the box.",
    ),
    (
        "First setup",
        "Place the Aurora on a flat, dry surface near a grounded power outlet. "
        "Remove the water tank, rinse it and fill it with fresh cold water up to "
        "the MAX mark. Insert the tank firmly until it clicks. Press the power "
        "button and wait for the green light to stop blinking, which takes about "
        "forty seconds. Run one cycle without coffee to flush the internal pipes "
        "before the first cup.",
    ),
    (
        "Cleaning and descaling",
        "Descale the machine every three months, or when the orange descaling "
        "light turns on. Mix one sachet of descaling powder with half a litre of "
        "water, pour the solution into the tank and start the descaling program "
        "by holding the steam button for five seconds. The program lasts about "
        "twenty-five minutes and must not be interrupted. Afterwards rinse the "
        "tank and run two cycles with clean water. Wash the drip tray and the "
        "milk jug by hand, never in a dishwasher.",
    ),
    (
        "Troubleshooting and warranty",
        "If the coffee is weak, check that the grind setting is not too coarse "
        "and that the filter is clean. If the red light blinks three times, the "
        "tank is empty or not seated correctly. A loud grinding noise usually "
        "means a foreign object is in the bean container: unplug the machine and "
        "empty the container. The warranty covers manufacturing defects for "
        "twenty-four months from the purchase date. Keep the receipt, because "
        "service requests are not accepted without proof of purchase.",
    ),
]


def build(path: Path) -> None:
    document = pymupdf.open()
    for title, body in PAGES:
        page = document.new_page()
        page.insert_text((60, 80), title, fontsize=20)
        page.insert_textbox(
            pymupdf.Rect(60, 110, 535, 780),
            body,
            fontsize=12,
        )
    document.save(path)


if __name__ == "__main__":
    target = Path(__file__).with_name("sample_handbook.pdf")
    build(target)
    print(f"Created {target}")
