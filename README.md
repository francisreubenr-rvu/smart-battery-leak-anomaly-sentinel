<p align="center">
  <img src="docs/images/banner.webp" alt="Battery Sentinel. Watches a small battery for gas, swelling and heat, and sounds the alarm without a network. Three simulated traces rise together and the state changes from normal to alarm." width="100%">
</p>

# Smart Battery Leak and Anomaly Sentinel

A failing lithium battery can leak vapour and swell before its voltage changes. This is a small ESP32 device that watches for both, along with heat. It learns what normal looks like for each sensor, combines the three into one score, and sounds its own buzzer. The alarm never waits for the internet.

> [!IMPORTANT]
> The results below come from simulation. The firmware compiles, but nothing has been measured on the real device yet. The gas sensor can't tell battery vapour from other fumes, so this detects a change, not a leak.

![The device's own dashboard in the alarm state, with gas far above its baseline and swelling rising](docs/images/dashboard.webp)

<p align="center"><sub>The dashboard the device serves over its own Wi-Fi, here fed with simulated readings.</sub></p>

## What it watches

| Signal | Sensor | Why |
|---|---|---|
| Gas | MQ-135 | Vapour gathering in a small space around the battery |
| Swelling | FSR-402 | The case pressing outward on a plate |
| Heat | DS18B20 | Whether a rise in the others came with warmth |

```mermaid
flowchart LR
  A["Three sensors<br/>once a second"] --> B["Compare each with<br/>its own normal"]
  B --> C["One combined<br/>score"]
  C --> D{"Too high for<br/>3 seconds?"}
  D -->|yes| E["Buzzer and light"]
  C -.-> F["Screen, dashboard<br/>and log"]
```

## How well it does in simulation

Twenty two-hour runs for each kind of test, indoors:

| Detector | Events caught | False alarms per hour | Time spent warning when nothing is wrong |
|---|---|---|---|
| The usual approach: one gas reading saved at start-up | 19% | 0.51 | 76% |
| **This one**: three sensors, each with a baseline that adapts | **100%** | **0** | **0%** |

It raises the alarm about 4 seconds into a gas event and about 104 seconds into slow swelling.

The simulation also showed where it falls short. Our first design locked up after one alarm, which is why this is version two. Breathing on the sensor still sets off a warning, and a very slow leak, under about 0.2 mV a second, is mistaken for normal drift. [All results](results/sim/results.md)

## Build and run it

**Try it without hardware.** You need Python and a C++ compiler.

```bash
git clone https://github.com/francisreubenr-rvu/smart-battery-leak-anomaly-sentinel.git
cd smart-battery-leak-anomaly-sentinel
pip install -r simulation/python/requirements.txt pytest
python -m pytest tests -q        # checks the firmware's detector matches the simulator
cd simulation/python
python run_benchmarks.py --seeds 20 --hours 2 --out ../../results/sim
```

**Put it on an ESP32** with [PlatformIO](https://platformio.org):

```bash
cd firmware
pio run -e esp32dev -t upload
pio device monitor -b 115200
```

The [setup guide](docs/04_setup_and_walkthrough.md) covers wiring, and there is a [ready-made image](firmware/prebuilt) to flash. The parts cost ₹1,715.

> [!CAUTION]
> Never puncture, crush, short, overcharge or heat a real battery. To test, use a swab with a little isopropyl alcohol, a thumb press and a warm hand. Keep the alcohol away from the gas sensor's heater.

## Read more

| To | Read |
|---|---|
| Understand the project | [Overview](docs/01_project_overview.md) |
| See the circuit and sums | [System design](docs/02_system_design.md) |
| Follow the maths | [Algorithm](docs/03_algorithm.md) |
| Check the evidence | [Benchmarks](docs/05_benchmarks_and_evals.md) and [critical review](docs/07_critical_review.md) |
| Read the paper | [paper.pdf](paper/paper.pdf) |
| Check the sources | [One page for each of the 24](research/sources/README.md) |

## Files

```text
firmware/      the ESP32 code and a ready-made image
simulation/    the simulator, and a Wokwi circuit
tests/         proof that both detectors agree
eval/          scripts for measuring the real device
results/       simulation results, and space for hardware ones
docs/          design, algorithm, setup and parts
paper/         the write-up
research/      sources and literature review
references/    the citation lists
process/       how the project was made
assets/        the original synopsis and photos
```

## Team

Francis Reuben R, Avaneesh Rajesh Shetty, Mohammed Affan Khan and Vivek Gowda BN, for Internet of Things (CS2404) at RV University, guided by Dr. Sheela S.

Made with AI assistance at the team's direction. [The process log](process/PROCESS_LOG.md) says how.
