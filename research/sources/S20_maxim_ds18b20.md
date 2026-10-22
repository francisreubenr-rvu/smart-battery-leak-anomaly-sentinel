# S20: DS18B20 Programmable Resolution 1-Wire Digital Thermometer

Source 20 of 24 in this project's reference list. Topic: **Sensor datasheets**.

## Citation

**IEEE**

[20] Maxim Integrated (now Analog Devices), "DS18B20 Programmable Resolution 1-Wire Digital Thermometer," Manufacturer datasheet, n.d. [Online]. Available: https://cdn.sparkfun.com/datasheets/Sensors/Temp/DS18B20.pdf (accessed Oct. 22, 2026).

**APA 7**

Maxim Integrated (now Analog Devices) (n.d.). *DS18B20 Programmable Resolution 1-Wire Digital Thermometer* [Manufacturer datasheet]. Retrieved October 22, 2026, from https://cdn.sparkfun.com/datasheets/Sensors/Temp/DS18B20.pdf

**BibTeX key:** `maxim_ds18b20` (see `references/references.bib`)

**Link:** https://cdn.sparkfun.com/datasheets/Sensors/Temp/DS18B20.pdf

## What the source says (paraphrased)

- Selectable 9 to 12 bit resolution; maximum conversion time 750 ms at 12 bits and 375 ms at 11 bits.
- Accuracy of plus or minus 0.5 C from -10 to +85 C; the bus needs a pull-up (4.7 k typical).
- Power-on reset value of the temperature register is 85 C, which firmware must treat as invalid.

## How this project uses it

11-bit non-blocking read, 4.7 k pull-up, 0.5 C sigma floor (v2), 85 C invalid-read check.

## Verification

Datasheet read by the research agent.
