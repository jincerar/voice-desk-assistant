# The body: what to buy

Status: planned. The assistant runs on a laptop today. I chose these parts and have not built the body yet, so read this as a shopping plan, with the open questions at the end. The pictures are mock-ups.

![Where each part runs](images/body-plan.png)

## The idea

- **The face moves to the desk.** A Raspberry Pi shows the face page full-screen on a 5 inch touch screen. Approve and Refuse become touches.
- **The laptop stays the brain.** Listening, speaking and the jobs keep running on the laptop. The body is a screen first, and later a microphone, a speaker and buttons.
- **No shell at first.** It is built open on the desk. A printed case comes later.
- **Its own power.** A USB-C supply. No battery.

## Step 1: the face

Prices are what I read at a Raspberry Pi distributor in Mexico on 1 December 2026, in pesos, with dollars at 19.63 pesos each. Shipping is not included. Check your own shop; the list matters more than the numbers.

| Part | Why | MXN | USD |
|---|---|---|---|
| Raspberry Pi 5, 2 GB | Runs the face page | 2,142 | 109 |
| Official Raspberry Pi touch screen, 5 inch (720 × 1280) | The face, and the approve touch | 1,148 | 58 |
| Official power supply | Weak supplies cause random faults | 354 | 18 |
| Official cooler | The Pi 5 needs it under a browser | 148 | 8 |
| Memory card, 64 GB | Holds the system | 374 | 19 |
| **Total** | | **4,166** | **212** |

A Raspberry Pi 4 with heat sinks brings the same list to about 185 dollars. I chose the Pi 5 because the board is the one part you cannot upgrade later without buying it again, and it is two to three times faster for a face drawn by a browser.

The screen measures 91.5 × 143.4 mm, with a visible area of 62 × 110 mm. It is upright by design. Lying on its side it gives a body about 16 cm wide.

## Step 2: voice, buttons and lights

Buy these after the face works. Prices are typical listings in Mexico on the same date.

| Part | Why | MXN | USD |
|---|---|---|---|
| Mini USB microphone | Plugs in with no driver; enough at desk distance | 154 | 8 |
| Speaker amplifier board (MAX98357A) | Drives a speaker from the Pi | 110 | 6 |
| Speaker, 40 mm, 3 W | The voice | 138 | 7 |
| Ring of 16 colour LEDs (WS2812B) | The glow | 168 | 9 |
| Level converter | Lets the Pi's 3.3 V signal drive the 5 V lights | 149 | 8 |
| Mechanical switches with keycaps | The talk button, and spares | 219 | 11 |
| Red emergency-stop button, 22 mm | The kill button, physically different on purpose | 200 | 10 |
| Jumper wires and a breadboard | Building without solder first | 220 | 11 |
| **Total** | | **1,358** | **69** |

A soldering kit with a multimeter adds about 20 to 28 dollars, once.

The whole body comes to about 281 dollars with the Pi 5.

## What is still unknown

- **How the Pi reaches the face.** Today the face page only answers on the laptop itself, on purpose. Showing it on a Pi over home Wi-Fi needs a change to the program that is not written yet, and it has to keep the rule that only the real face can approve.
- Whether a full-screen browser with an animated face runs smoothly on 2 GB.
- Which cables come in the screen's box.
- The ring of lights connects differently on a Pi 5 than on a Pi 4. Both ways are documented and neither is tested here.

If you build it before I do, open an issue and tell me what you learned.

![The face on the screen, as a mock-up](images/desk-mockup.png)
