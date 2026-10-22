# S17: Analog to Digital Converter (ADC), ESP-IDF Programming Guide v4.4 (ESP32)

Source 17 of 24 in this project's reference list. Topic: **Platform documentation**.

## Citation

**IEEE**

[17] Espressif Systems, "Analog to Digital Converter (ADC), ESP-IDF Programming Guide v4.4 (ESP32)," Online documentation, 2022. [Online]. Available: https://docs.espressif.com/projects/esp-idf/en/v4.4/esp32/api-reference/peripherals/adc.html (accessed Oct. 22, 2026).

**APA 7**

Espressif Systems (2022). *Analog to Digital Converter (ADC), ESP-IDF Programming Guide v4.4 (ESP32)* [Online documentation]. Retrieved October 22, 2026, from https://docs.espressif.com/projects/esp-idf/en/v4.4/esp32/api-reference/peripherals/adc.html

**BibTeX key:** `espidf_adc` (see `references/references.bib`)

**Link:** https://docs.espressif.com/projects/esp-idf/en/v4.4/esp32/api-reference/peripherals/adc.html

## What the source says (paraphrased)

- States that ADC2 is used by the Wi-Fi driver, so ADC2 pins cannot be read while Wi-Fi is active; analog inputs therefore go on ADC1 (GPIO32 to GPIO39).
- Gives the recommended input range per attenuation; at 11 dB the usable range is about 150 to 2450 mV.
- Describes eFuse-based calibration of the ADC reference (used by the Arduino analogReadMilliVolts call).

Short quotation used in this project: "ADC2 is used by the Wi-Fi driver" (Espressif Systems, 2022).

## How this project uses it

Pin map (ADC1 only), MQ-135 divider ratio, calibration choice.

## Verification

Read by the research agent. The fetched page was truncated before the attenuation table; the 150 to 2450 mV range came from the indexed text of the same page.

## Limits and caveats

Newer ESP-IDF versions name the 11 dB setting 12 dB; Arduino-ESP32 docs quote a different range (150 to 3100 mV). The project keeps the conservative 2450 mV ceiling.
