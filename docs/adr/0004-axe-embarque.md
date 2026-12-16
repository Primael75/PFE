# ADR-0004 - Embedded axis: an indoor drone driven by agents through MCP

- **Status:** accepted for the architecture, the safety rules and the hardware
  criteria; the hardware purchase is deferred to sprint 3 (see "Purchase")
- **Date:** 28 November 2026; prices updated 2 December 2026; decision
  4 December 2026
- **Deciders:** project team
- **Written by:** Messan (task M8: context, decision, safety rules, purchase,
  consequences) and Mamadou (task MD4: hardware)

## Context

- Deliverable v4.2 puts out of scope "outdoor drone, spraying of products,
  and any physical action without explicit authorisation" (section 3.4).
- Decisions already taken by the team for the embedded axis: water spraying
  only, indoor flight over a model, explicit authorisation by a person
  before any physical action.
- The benchmark (task MD1, `docs/embedded/benchmark.md`) recommends a PX4
  quadcopter driven through the MCP server `hieutachi/mavlink-mcp` (MIT).
  The Crazyflie named in the sprint plan does not speak MAVLink and its
  Python library is GPL (see "Licences").
- The MD3 trial (`docs/trials/embedded-sitl.md`) passed on 27 November 2026:
  an agent reads the state of a simulated PX4 drone through `mavlink-mcp` in
  read-only mode, 2.0 s at p95, and the 8 tools able to move the drone are
  rejected.
- Regulation: EASA's draft acceptable means of compliance state that
  Regulation (EU) 2019/947 "does not apply to indoor UAS operations"
  (https://www.easa.europa.eu/ga/downloads/45385/en). The rules of the
  building where the drone flies still apply: to confirm with the school
  before the first flight.

## Decision

1. **Architecture.** An indoor PX4 quadcopter. The agent drives it through
   `mavlink-mcp`, run as a separate service: agent -> MCP -> MAVLink -> PX4.
   The same chain runs in simulation (PX4 SITL) and on the drone.
2. **Scope.** Indoor flight over the model only; water only, never a
   product; photos from the camera fixed above the model (see "Camera").
3. **Read-only by default.** The tools that move the drone or switch the
   pump stay disabled until the safety rules below are built and tested in
   simulation.
4. **Hardware criteria.** Option A or option B (see "Hardware") is chosen in
   sprint 3, with the funding. Safety comes first: option A is eligible only
   if a netted flying space or prop guards for 10" props are available
   before the first flight; otherwise option B, whose guard ring is built in.
5. **Purchase deferred to sprint 3**, for the reasons given in "Purchase".

## Safety rules

1. **Explicit authorisation.** Every physical action (arming, take-off,
   mission start, pump) is proposed by the agent and executed only after a
   person approves that exact action. The approval is logged. Until this
   mechanism exists and is tested, the action tools stay disabled.
2. **Safety pilot.** At every real flight, a person holds the radio
   transmitter and can take over or stop the motors at any time. No tool
   can disable this.
3. **Simulation first.** Every mission is flown in simulation before it is
   flown on the drone.
4. **Flight volume.** A PX4 geofence and a height limit match the indoor
   flying space; the drone never flies outdoors.
5. **Water only**, at most the 20 ml tank.
6. **People.** Nobody under the drone; only team members present during a
   flight.
7. **Batteries.** LiPo batteries charged under supervision, stored in a
   safety bag.
8. **Network.** The drone's MCP server is reachable only inside the team's
   tailnet, and receives no user token unless one of its tools needs it.

## Purchase

**Status on 16 December 2026: not ordered. Fallback to simulation only until
the funding is decided (decision block at the end of this section).**

The decision follows decisions 4 and 5, in this order:

1. **Funding**: how much, from whom, and how a purchase is paid.
2. **Option**: A if its conditions hold, otherwise B (decision 4).
3. **Order**, or **fallback to simulation only**, recorded with its reason.

Until an order is placed, the axis works in simulation with the MD3 chain,
and the approval gate of rule 1 is tested there (`docs/trials/embedded-approval.md`).

### Conditions, as known on 15 December 2026

| Condition | State | What settles it | Owner |
| --- | --- | --- | --- |
| Funding | Not decided: the school's bodies are to be contacted, then a choice between a contribution of the members and the school's aid | An amount and a payer | Primaël and Kadidiatou, with the teachers |
| Seller's answers to the five checks (option A) | Not received | ESCs, radio protocol and band, battery cells, genuine Pixhawk 4, a working demo | To assign |
| Netted flying space or 10" prop guards (option A) | None found: no guard for this frame and prop size on sale in France | A space with a net, or a printed guard tested on the bench | To assign |
| Building rules for indoor flight | Not confirmed | The school's answer | To assign |
| Wi-Fi link of option A | The DroneBridge ESP32-C6 Mini was in stock on 2 December and is **out of stock on 15 December**; the shop is closed from 31 December 2026 to 24 January 2027 | Another source of the same board, the DroneBridge firmware on another ESP32 board, or the lot's own telemetry radio if its band is legal | To assign |

If the funding is not settled, or option A fails a check and option B does
not fit the funding, the fallback is simulation only, as the options table
already says.

### Quote, option A, prices read on 15 December 2026

Prices of 2 December 2026 re-read on the supplier's page on 15 December,
except the lot, the connectors and the printed parts.

| Item | Price (EUR, incl. VAT) | Supplier | State on 15 December |
| --- | ---: | --- | --- |
| Used lot (F450, Pixhawk 4, PM07, GPS, telemetry, 2 batteries, chargers, transmitter) | 250.00 | Private seller | Not bought; listing of 25 November not re-checked; checks unanswered |
| MicoAir MTF-01 flow and distance sensor | 26.69 | rotorama.com | In stock, same price |
| DroneBridge ESP32-C6 Mini board | 26.39 (21.99 excl. VAT) | drone-bridge.com | **Out of stock**; shop closed 31 December to 24 January; shipping shown at checkout |
| Cytron micro submersible pump | 2.95 | kubii.com | In stock (31), same price |
| Pololu RC switch with MOSFET #2802 | about 12.10 (USD 10.95 + VAT; EU price not confirmed) | pololu.com | In stock (468), same price in USD; shipping to France not shown |
| XT30/XT60 adapters and LiPo safety bag | 13.70 | drone-fpv-racer.com | Not re-checked since 27 November |
| Prop guards or net, water tank and nozzle | not confirmed | 3D printing | Not started |
| **Drone total** | **about 332** | | Shipping not included |
| Logitech C920 camera | 99.95 (plus 0.05 recycling charge) | ldlc.com | In stock, same price |
| **Total** | **about 432** | | Worst case about 619 (see the five checks) |

Option B was not re-read on 15 December: its prices are those of 2 December.

### Decision block

| | |
| --- | --- |
| Decision date | 16 December 2026 |
| Funding (amount, payer, how it is paid) | Not decided. Primaël and Kadidiatou are to find a slot with the teachers to settle it |
| Option retained, with the conditions met | None: no option can be bought without funding. Option A also still lacks the seller's answers, a net or prop guards, and a Wi-Fi board in stock |
| Cost, shipping included | None committed; the option A quote above is about 432 EUR, shipping excluded |
| Expected delivery date | None |
| Order placed (date, supplier), or fallback to simulation with its reason | **Fallback to simulation only**, because the funding is not decided. The axis keeps the MD3 chain and the approval gate tested in PX4 SITL |
| Items lent or paid by someone else, and their owner | None |

This decision is reopened once the funding is settled: the order then follows
the three steps above, with the quote re-read on that day.

## Options considered

| Option | Verdict |
| --- | --- |
| **PX4 quadcopter driven through `mavlink-mcp`** | **Chosen**: MAVLink standard, same chain in simulation and on the drone, permissive licences |
| Crazyflie (named in the sprint plan) | Not retained: no MAVLink, GPL Python library (see "Licences") |
| Ready-made indoor PX4 drone (ModalAI Starling 2, ARK Pi6X Flow) | Not retained: out of budget (see "Hardware") |
| Simulation only for the whole PFE | Not retained now; it becomes the fallback if no funding is found in sprint 3 |

## Hardware

**Proposed: option A, the used F450 + Pixhawk 4 lot found on 25 November
2026 at 250 EUR, adapted for indoor flight: about 332 EUR for the drone and
about 432 EUR with the fixed camera, before shipping.** It is the drone the
benchmark recommends (`docs/embedded/benchmark.md`). Option B, a new 3.5"
ducted build at about 623 EUR, is the fallback if the lot falls through,
or if no netted space or prop guards are ready before the first flight.
The lot is not bought yet: the seller's answers to the checks below are
pending.

What the hardware must allow, from the decisions already taken by the team
(indoor flight over a model, water spraying only) and from MD3:

- **PX4 and MAVLink**, so the chain tried in MD3 (agent -> `mavlink-mcp`
  -> MAVLink -> PX4, `docs/trials/embedded-sitl.md`) applies unchanged.
- **No GPS indoors**: position comes from optical flow and a downward
  distance sensor.
- **About 50 g of payload** besides the battery (pump, tube, 20 ml of
  water), and an autopilot output that switches the pump.
- **Indoor safety**: guarded propellers or a netted flying space, a safety
  pilot with a radio transmitter, radio bands legal in France.

### Option A (proposed): the used lot, adapted for indoor flight

The seller's listing, received on 25 November 2026, names: F450 frame,
Holybro PM07, Pixhawk 4, Holybro GPS, telemetry, 2 batteries, chargers,
transmitter, motors and propellers, 250 EUR for the lot. Nothing else is
stated: no ESC, receiver, band or battery model.

**Condition: option A is only retained if a netted flying space or printed
prop guards are available before the first flight; otherwise option B.**
The F450's 10" props are the main indoor risk, and no guard for this frame
and prop size was found on sale in France.

| Item | Model | Price (EUR, incl. VAT) | Supplier | Licence | Role |
| --- | --- | ---: | --- | --- | --- |
| Used lot | F450 frame, Pixhawk 4, Holybro PM07, Holybro GPS, telemetry radio, 2 batteries, chargers, transmitter, motors, propellers | 250.00 | Private seller (second-hand listing), hand-over in person | PX4 BSD-3-Clause on the Pixhawk 4; other firmware to read on the parts | Airframe, autopilot, power, safety pilot |
| Flow + distance sensor | MicoAir MTF-01 (optical flow + ToF 2 cm to 8 m, UART, MAVLink) | 26.69 | [rotorama.com](https://rotorama.com/product/micoair-mtf-01-optical-flow-a-range-sensor), Czech Republic | closed firmware, see licences | Indoor position without GPS, on TELEM2 |
| MAVLink link | DroneBridge ESP32-C6 Mini Board | 26.39 (21.99 excl. VAT, VAT added by us) | [drone-bridge.com](https://drone-bridge.com/shop), Germany | DroneBridge Apache-2.0 | Wi-Fi link to the laptop running `mavlink-mcp`, on TELEM1 |
| Pump | Cytron micro submersible pump, 3-5 V, 30 g, tube included | 2.95 | [kubii.com](https://www.kubii.com/fr/kits-de-composants/3715-micro-pompe-a-eau-submersible-dc-3v-5v-3272496312029.html) | hardware | Water |
| Pump switch | Pololu RC switch with MOSFET #2802 | about 12.10 (USD 10.95 + VAT; EU price not confirmed) | [pololu.com](https://www.pololu.com/product/2802) | hardware | Turns an AUX output into on/off |
| Connectors, safety | XT30/XT60 adapters + LiPo safety bag | 13.70 (checked 27 November, not re-checked) | [drone-fpv-racer.com](https://www.drone-fpv-racer.com/recherche?s=xt30) | hardware | Charging lead, storage |
| Prop guards or net | 3D-printed guards for 10" props, or a netted flying space | price not confirmed | 3D printing (see funding) | - | Indoor safety |
| Water tank, nozzle | 3D-printed or a small bottle | price not confirmed | 3D printing | - | About 20 ml of water |
| **Drone total** | | **about 332** | | | Shipping not included |
| Camera | Logitech C920 webcam, 1080p, fixed above the model | 99.95, in stock | [ldlc.com](https://www.ldlc.com/en/product/PB00195707.html) | none needed (USB video class) | Photos of the model |
| **Total** | | **about 432** | | | |

Prices other than the lot were checked on 2 December 2026 (first check on
27 November); every item above was in stock that day. VAT "added by us" is
20 % French VAT on prices shown without it; US-dollar prices use the ECB
rate of 2 December 2026 (1 EUR = 1.0856 USD).

**What the lot already gives.** PX4 still supports the Pixhawk 4, although
the board is discontinued ([PX4 page](https://docs.px4.io/main/en/flight_controller/pixhawk4)):
firmware `px4_fmu-v5_default`, 8 MAIN and 8 AUX outputs, ports TELEM1,
TELEM2 and TELEM4. The pump switch goes on a free AUX output; the flow
sensor and the Wi-Fi bridge each take a TELEM port.

**Why a Wi-Fi bridge although the lot has a telemetry radio.** The listing
does not give the radio's band. 915 MHz is not an EU band, and 433 MHz
telemetry radios usually emit about 100 mW while France allows 10 mW in
433.05-434.79 MHz (ERC Recommendation 70-03). Indoors, Wi-Fi also needs no
dongle. DroneBridge for ESP32 is documented by PX4
([ESP32 Wi-Fi module](https://docs.px4.io/main/en/telemetry/esp32_wifi_module.html)).

**How the flow sensor is set up.** The MTF-01 runs in its PX4 MAVLink mode
on a TELEM port; from PX4 v1.17, MicoAir also asks for `MAV_PROTO_VER` = 1
([MicoAir PX4 guide](https://micoair.com/en/docs/sensors/sensors/mtf-01-sensors)).
Check: `DISTANCE_SENSOR` and `OPTICAL_FLOW_RAD` messages appear in
QGroundControl's MAVLink inspector, over USB.

**Checks before paying**, and what each failure costs:

| Check | If it fails |
| --- | --- |
| ESCs included (not named in the listing) | About 40 to 60 EUR for four (estimate of 25 November, not re-checked); offer 200 to 220 EUR for the lot |
| Transmitter protocol and receiver included; legal 2.4 GHz band | RadioMaster Pocket ELRS (85.90) + Matek ELRS R24-D (23.90) + 2 x 18650 cells (17.80, out of stock on 2 December): 127.60 EUR, prices of option B |
| Genuine Pixhawk 4 (photo of the serial number) | Do not buy: clones are common second-hand |
| Battery cell count and condition (not swollen, balanced cells) | Batteries to replace, price depends on the cell count |
| Powered on with QGroundControl: GPS, compass and telemetry answer | Do not buy without a working demo, or a video of it |

Worst case, ESCs missing and radio unusable: about 619 EUR with the camera,
or about 569 to 589 EUR if the seller accepts 200 to 220 EUR. That is close
to option B, so a failed check is a reason to negotiate or switch.

**How the agent switches the pump.** A free autopilot output is set to
"Peripheral via Actuator Set 1"; the command `MAV_CMD_DO_SET_ACTUATOR`
(MAVSDK `set_actuator`) then drives the Pololu switch, also as a mission
item ([PX4 generic actuator control](https://docs.px4.io/main/en/payloads/generic_actuator_control.html)).
In `mavlink-mcp` this is an action tool: it stays disabled until the
team's rule (explicit authorisation before any physical action) is built.

### Option B (fallback): a new 3.5" ducted build

If the lot is sold or fails the checks. About 523 EUR for the drone, about
623 EUR with the same camera, from about six shops (prices of 2 December
2026; about 498 and 598 EUR on 27 November).

| Item | Model | Price (EUR, incl. VAT) | Supplier | Licence | Role |
| --- | --- | ---: | --- | --- | --- |
| Frame | SpeedyBee Bee35, 3.5", 138 g, guard ring | 38.66 (32.22 excl. VAT, VAT added by us) | [speedybee.com](https://www.speedybee.com/speedybee-bee35-3-5-inch-frame/), outside the EU | hardware | Guarded frame |
| Flight controller + ESC | MicoAir743-Lite stack, 50 A, PX4 pre-flashed | 88.42 (USD 74.99 + 5 shipping, VAT added by us), in stock | [store.micoair.com](https://store.micoair.com/product/micoair743-lite/), outside the EU | PX4 BSD-3-Clause; ESC firmware Bluejay GPL-3.0 | Autopilot, pump output |
| Motors | 4 x T-Motor F2004 3000KV | 91.60 (4 x 22.90) | [drone-fpv-racer.com](https://www.drone-fpv-racer.com/en/t-motor-f2004-3000kv-motors-7324.html) | hardware | Propulsion |
| Propellers | 2 packs HQProp Duct T90MMX3 | 7.80 (2 x 3.90) | [drone-fpv-racer.com](https://www.drone-fpv-racer.com/en/hqprop-duct-t90mmx3-2cw2ccw-pc-9525.html) | hardware | Props and spares |
| Flow + distance sensor | MicoAir MTF-01 | 26.69 | [rotorama.com](https://rotorama.com/product/micoair-mtf-01-optical-flow-a-range-sensor), Czech Republic | closed firmware, see licences | Indoor position without GPS |
| Batteries | 2 x Tattu R-Line 4S 850 mAh, XT30 | 49.80 | [drone-fpv-racer.com](https://www.drone-fpv-racer.com/batterie-lipo-tattu-r-line-4s-850mah-150c-version-50-fpv-12540.html) | hardware | Power |
| Charger | SkyRC e455, mains, 2-4S | 36.90, out of stock on 2 December | [drone-fpv-racer.com](https://www.drone-fpv-racer.com/skyrc-chargeur-e455-lipo-life-lihv-nimh-50w-7117.html) | hardware | Charging |
| Connectors, safety | XT30/XT60 adapters + LiPo safety bag | 13.70 (not re-checked) | [drone-fpv-racer.com](https://www.drone-fpv-racer.com/recherche?s=xt30) | hardware | Charging lead, storage |
| Radio transmitter | RadioMaster Pocket ELRS 2.4 GHz (EU LBT firmware to confirm: the shop page does not say) | 85.90 | [drone-fpv-racer.com](https://www.drone-fpv-racer.com/radio-pocket-elrs-24g-radiomaster-11580.html) | EdgeTX GPL-2.0, ExpressLRS GPL-3.0 | Safety pilot |
| Transmitter batteries | 2 x 18650 cells (Murata VTC6) | 17.80, out of stock on 2 December | [drone-fpv-racer.com](https://www.drone-fpv-racer.com/recherche?s=18650) | hardware | The transmitter ships without |
| Radio receiver | Matek ELRS R24-D | 23.90 | [drone-fpv-racer.com](https://www.drone-fpv-racer.com/matek-recepteur-elrs-r24-d-8909.html) | ExpressLRS GPL-3.0 | Receiver named as tested in PX4's CRSF page |
| MAVLink link | DroneBridge ESP32-C6 Mini Board | 26.39 (VAT added by us) | [drone-bridge.com](https://drone-bridge.com/shop), Germany | DroneBridge Apache-2.0 | Wi-Fi link to the laptop |
| Pump | Cytron micro submersible pump | 2.95 | [kubii.com](https://www.kubii.com/fr/kits-de-composants/3715-micro-pompe-a-eau-submersible-dc-3v-5v-3272496312029.html) | hardware | Water |
| Pump switch | Pololu RC switch with MOSFET #2802 | about 12.10 | [pololu.com](https://www.pololu.com/product/2802) | hardware | On/off from a PX4 output |
| Water tank, nozzle | 3D-printed or a small bottle | price not confirmed | - | - | About 20 ml of water |
| **Drone total** | | **about 523** | | | Shipping, and customs on non-EU orders, not included |

**Why 3.5" ducted for option B.** Estimated take-off weight is about
425 g: frame 138 g, motors 66 g, electronics and radios about 35 g, props
9 g, battery 100 g, payload 60 g, wiring 15 g. The frame's own guidance
(1806-2006 motors, 900-1500 mAh 4S) covers it, and the guard ring is the
indoor safety measure.

**Ready-made alternative, not retained:** DroneBlocks DEXI 3 kit (3"
ducted, PX4, flow and distance sensor, radio, battery, charger), about
736 EUR (USD 799) before shipping, VAT and duty, from the US
([droneblocks.io](https://droneblocks.io/product/dexi-3-single/)): over
budget, payload not published.

**Alternatives searched on 2 December 2026, none retained:**

- Cheaper flow sensor: MicoAir MTF-02P (flow + 6 m lidar, 1.5 g), 20.49 EUR,
  in stock at [rotorama.com](https://www.rotorama.com/product/micoair-mtf-02p),
  6.20 EUR less than the MTF-01. The shop states PX4 compatibility; to
  confirm on the bench that its MAVLink mode feeds PX4's flow and distance
  before swapping.
- New kits: Holybro QAV250 ARF (209.90 EUR at studioSPORT, France, no
  flight controller) plus a Pixhawk 6C Mini (179 EUR, out of stock) comes to
  about 450 EUR or more before battery and radio, with unguarded 5" props:
  not cheaper than option B. Holybro X500 V2 ARF (349.90 EUR) is larger than
  the F450.
- Other flight controller for option B: Kakute H7 Mini, on PX4's supported
  list, about 91 EUR in France (search result, page not opened); its pump
  output is unverified.
- Second-hand: a Pixhawk 4 Mini (100 EUR) and a QAV250 (70 EUR) on Vinted,
  location and contents not shown. Leboncoin and eBay refused automated
  reading: to search by hand.
- Ready-made indoor PX4 drones (ModalAI Starling 2, ARK Pi6X Flow) start
  near 900 USD for a board alone and about 2,950 USD for a drone: out of
  budget.

### Option A against option B

| | A: used F450 lot | B: new 3.5" ducted |
| --- | --- | --- |
| Price with camera | about 432 EUR; worst case about 619 | about 623 EUR |
| Indoor safety | 450 mm frame, 10" props: guards or a net needed | Guard ring built in, about 425 g |
| Payload for the pump | Not published for these motors; to measure on the bench | Estimated, thrust unverified |
| Availability | One listing, hand-over in person | About six shops, 7 to 20 days from outside the EU |
| Autopilot | Pixhawk 4, discontinued but supported by PX4, with years of users | MicoAir743-Lite, supported from PX4 v1.17, few users yet |
| Spares | Second-hand only for the Pixhawk 4 | New parts in stock |

### Camera: on the drone or fixed above the model

| | (a) Seeed XIAO ESP32S3 Sense on the drone | (b) Logitech C920 fixed above the model |
| --- | --- | --- |
| Price | 16.55 EUR, out of stock, new stock expected 15 January 2027 ([kiwi-electronics](https://www.kiwi-electronics.com/en/development-boards-213/seeed-studio-xiao-esp32s3-sense-11430)) | 99.95 EUR, in stock |
| Weight on the drone | Not published, plus about 110 mA; eats into the payload | 0 g |
| Software | ESP-IDF and esp32-camera, Apache-2.0 | OpenCV, Apache-2.0, on the laptop |
| Position of each photo | Timestamp matched to PX4's local position: inherits the flow sensor's drift | One fixed mapping from markers at the model's corners: exact model coordinates |
| Radio | A third 2.4 GHz radio on the drone | None |

**Chosen: (b), the fixed camera,** for either option. It adds no weight on
the drone, and a fixed calibration gives every photo exact coordinates on
the model.

### Licences (ENF-11)

ENF-11: no AGPL or non-commercial dependency in the served code; copyleft
software only as a separate service or on a separate device (AGENTS.md).
Each licence file was opened in the project's repository on 27 November
2026.

| Software | Runs on | Licence | Verdict |
| --- | --- | --- | --- |
| [PX4 Autopilot](https://github.com/PX4/PX4-Autopilot/blob/main/LICENSE) | Flight controller (A and B) | BSD-3-Clause | OK |
| [MAVSDK-Python](https://github.com/mavlink/MAVSDK-Python/blob/main/LICENSE.txt) | Laptop, inside `mavlink-mcp` | BSD-3-Clause | OK |
| [mavlink-mcp](https://github.com/hieutachi/mavlink-mcp/blob/main/LICENSE) | Laptop, separate service | MIT | OK |
| [DroneBridge for ESP32](https://github.com/DroneBridge/ESP32/blob/master/LICENSE) | Wi-Fi module | Apache-2.0 | OK |
| [OpenCV](https://github.com/opencv/opencv/blob/5.x/LICENSE) | Laptop, camera | Apache-2.0 | OK |
| [QGroundControl](https://github.com/mavlink/qgroundcontrol/blob/master/LICENSE-APACHE) | Laptop, setup only | Apache-2.0 or GPL-3.0 | OK: separate program, not imported |
| Lot's ESC and transmitter firmware (A) | ESCs, transmitter | Not known until the parts are seen | OK whatever it is: separate devices, never imported |
| [ExpressLRS](https://github.com/ExpressLRS/ExpressLRS/blob/master/LICENSE) | Transmitter and receiver (B, or A if the lot's radio is replaced) | GPL-3.0 | OK: separate devices, not imported |
| [EdgeTX](https://github.com/EdgeTX/edgetx/blob/main/LICENSE) | Transmitter (same) | GPL-2.0 | OK: separate device |
| [Bluejay](https://github.com/bird-sanctuary/bluejay/blob/main/COPYING) | ESC (B) | GPL-3.0 | OK: separate device |
| MTF-01 firmware | Flow sensor (A and B) | Closed, no licence file | To accept explicitly: firmware of a separate device, never imported. Open alternative listed by PX4: ThoneFlow-3901U with a VL53L1X (price not confirmed) |

**Crazyflie, as asked by the task.** Its firmware is
[GPL-3.0](https://github.com/bitcraze/crazyflie-firmware/blob/master/LICENSE.txt)
(acceptable on the drone). Its Python library, needed to drive it, is GPL:
[`LICENSE.txt`](https://github.com/bitcraze/crazyflie-lib-python/blob/master/LICENSE.txt)
holds GPL-2.0 while `pyproject.toml` declares GPLv3. Our code could not
import it; it would have to run as a separate service. The
[AI-deck camera examples](https://github.com/bitcraze/aideck-gap8-examples)
carry no licence at all. The Crazyflie does not speak MAVLink either, so
the MD3 chain would not apply: not retained.

### Funding, loans and flying space

What the embedded axis needs, besides the parts priced above:

| Need | Detail |
| --- | --- |
| 3D printing | Prop guards for 10" props, water tank and nozzle |
| Flying space | An indoor space with a net |
| Tools on loan | Soldering station, bench power supply, LiPo charging area |
| Hardware budget | About 432 EUR (option A) or 623 EUR (option B), and how a purchase is paid: ordered for the project, or refunded on invoice. A second-hand lot paid in cash needs a receipt from the seller |

Any part lent or paid for by someone else is recorded here with its
owner, so it can be returned at the end of the project.

### Open risks

- **Lot not confirmed.** ESCs, radio protocol, telemetry band, battery
  cells and the genuine Pixhawk 4 are unknown until the seller answers.
- **Indoor safety of a 450 mm frame.** 10" props need guards or a net:
  no guard for this frame and prop size was found on sale in France.
  Option A is conditional on them (see option A).
- **Payload and flight time unverified** for both options: bench-test
  thrust with the pump and full tank before the first flight.
- **Flow sensor conditions.** The MTF-01 needs more than 60 lux; plan a
  matte, textured surface under the model.
- **2.4 GHz crowding.** The radio and the Wi-Fi bridge share the band: fix
  the Wi-Fi channel, or take an 868 MHz ELRS module.
- **Water near electronics.** The pump dribbles rather than sprays; keep
  the tank below and away from the Pixhawk and the ESCs.
- **Option B only:** frame fit of the 30.5 mm board in the Bee35 (advised
  against by SpeedyBee), the new MicoAir743-Lite board, and 7 to 20 days
  of delivery from outside the EU.

## Consequences

- **Positive:**
  - the agent, the MCP server and the safety rules are tried in simulation
    first, on the same chain as the real drone;
  - nothing moves without a person's approval and a safety pilot;
  - the hardware choice is made with the funding known, so no part is bought
    twice.
- **Negative and risks:**
  - no real flight before the hardware is bought in sprint 3: the indoor
    flights move later in the plan;
  - the authorisation mechanism (rule 1) does not exist yet: it must be
    built and tested before any action tool is enabled;
  - `mavlink-mcp` needs fastmcp 2 while the project pins fastmcp 4: it runs
    as a separate service, in its own environment;
  - if no funding is found, the axis stays in simulation.
- **To do (sprint 3):** contact the school's bodies and decide the funding;
  choose option A or B and order; confirm the building's rules for indoor
  flight; build and test the authorisation mechanism in simulation.

## References

- Deliverable v4.2, section 3.4 (out of scope), ENF-11.
- Benchmark MD1: `docs/embedded/benchmark.md`.
- Trial MD3: `docs/trials/embedded-sitl.md`.
- EASA, draft AMC and GM to Regulation (EU) 2019/947:
  https://www.easa.europa.eu/ga/downloads/45385/en.
