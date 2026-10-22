# 6. Bill of materials

## 6.1 Synopsis estimate (submitted)

![Synopsis BOM estimate](../assets/images/bom_estimate_from_synopsis.jpeg)

The synopsis estimated Rs 1,746 including 18% GST, against an approved range of Rs 1,150 to
Rs 2,200. It assumed robu.in / robokits.co.in list prices and included an enclosure.

## 6.2 Actual purchase (Bengaluru shop estimate slip)

![Shop bill](../assets/images/shop_bill_polyman_estimate.jpeg)

| # | Item on the slip | Interpreted as | Qty | Unit (Rs) | Line (Rs) | Role |
|---|---|---|---|---|---|---|
| 1 | ESP 32 Tc | ESP32 DevKit, Type-C (WROOM-32 class) | 1 | 490 | 490 | MCU, Wi-Fi |
| 2 | MQ135 | MQ-135 module | 1 | 130 | 130 | Gas / VOC channel |
| 3 | Force | Force-sensing resistor (FSR-402 class) | 1 | 490 | 490 | Swelling channel |
| 4 | DS18B20 | Waterproof DS18B20 probe | 1 | 90 | 90 | Temperature |
| 5 | Buzzer | Active buzzer | 1 | 25 | 25 | Local alarm |
| 6 | RGB | RGB LED | 3 | 10 | 30 | Status |
| 7 | 0.96 LED | 0.96 in OLED (SSD1306, I2C 128x64) | 1 | 220 | 220 | Local display |
| 8 | B/B | Breadboard (full) | 1 | 90 | 90 | Prototype |
| 9 | Mix Resistor | Mixed resistor pack | 1 | 85 | 85 | Dividers, pull-up, LED |
| 10 | 5x5 | 5 x 5 cm perfboard (interpretation) | 1 | 75 | 75 | Sensor head base |
| 11 | B/B Small | Small breadboard | 2 | 60 | 120 | Sensor bay, alarm board |
| 12 | Jumper | Jumper wire packs | 2 | 45 | 90 | Wiring |
| | **Billed total** | | | | **1,935** | |
| | Discount | | | | -220 | |
| | **Paid** | | | | **1,715** | |

Notes on reading the slip: the jumper line was corrected by hand on the slip and resolves to a
total of Rs 90; "0.96 LED" is the 0.96 inch OLED; "5x5" is read as a perfboard and the team
should confirm it.

## 6.3 Variance

| Comparison | Rs | Percent |
|---|---|---|
| Paid vs synopsis estimate (1,715 vs 1,746) | -31 | -1.8% |
| Billed before discount vs estimate (1,935 vs 1,746) | +189 | +10.8% |
| Paid vs approved ceiling (2,200) | 485 under | |

Line-level differences: the FSR cost Rs 490 against Rs 354 estimated, the ESP32 Rs 490 against
Rs 472 and the OLED Rs 220 against Rs 212; the enclosure (Rs 295 estimated) was not bought,
which is what keeps the total inside the estimate.

## 6.4 Not purchased (optional)

| Item | When needed | Approx. cost |
|---|---|---|
| Lidded plastic food box | Vapour bay (household item) | 0 to 50 [HW-TBD] |
| BC547 NPN + 1k resistor | Only if the buzzer draws more than about 12 mA at 3.3 V | under 10 |
| Humidity sensor (e.g. an SHT or DHT class part) | Strongly recommended: humidity is the main MOX confounder [S11], [S12] | 150 to 300 |
| Calibration weights | Repeatable force trials | household items |
