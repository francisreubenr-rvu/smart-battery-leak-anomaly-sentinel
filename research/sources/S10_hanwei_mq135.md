# S10: Technical Data MQ-135 Gas Sensor

Source 10 of 24 in this project's reference list. Topic: **Sensor datasheets**.

## Citation

**IEEE**

[10] Hanwei Electronics Co., Ltd., "Technical Data MQ-135 Gas Sensor," Manufacturer datasheet, n.d. [Online]. Available: https://www.olimex.com/Products/Components/Sensors/Gas/SNS-MQ135/resources/SNS-MQ135.pdf (accessed Oct. 22, 2026).

**APA 7**

Hanwei Electronics Co., Ltd. (n.d.). *Technical Data MQ-135 Gas Sensor* [Manufacturer datasheet]. Retrieved October 22, 2026, from https://www.olimex.com/Products/Components/Sensors/Gas/SNS-MQ135/resources/SNS-MQ135.pdf

**BibTeX key:** `hanwei_mq135` (see `references/references.bib`)

**Link:** https://www.olimex.com/Products/Components/Sensors/Gas/SNS-MQ135/resources/SNS-MQ135.pdf

## What the source says (paraphrased)

- SnO2 metal-oxide sensing layer with a 5 V heater of about 33 ohm (so roughly 150 mA and under 800 mW of heating).
- Requires a preheat of more than 24 hours before first use.
- Lists ammonia, NOx, alcohol, benzene, smoke and CO2 as target gases; carbonate solvents are not listed.
- Its characteristic curves show that temperature and humidity shift the sensor resistance.

## How this project uses it

Power budget, 24 h burn-in requirement, selectivity limitation, humidity confounder.

## Verification

Datasheet read by the research agent (Olimex mirror; an Electronicos Caldas mirror carries the same document).

## Limits and caveats

Module boards add a load resistor and comparator; exact module values must be measured.
