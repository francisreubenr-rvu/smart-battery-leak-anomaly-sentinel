"""Draws the design diagrams used in docs/ and the paper. Run: python make_diagrams.py"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

INK, MUTED, LINE = "#0b0b0b", "#52514e", "#c9c7c0"
BLUE, ORANGE, AQUA, RED, YEL, VIOLET = "#2a78d6", "#eb6834", "#1baf7a", "#e34948", "#eda100", "#6250d6"
plt.rcParams.update({"font.size": 8, "font.family": "DejaVu Sans"})


def box(ax, x, y, w, h, title, sub="", edge=INK, fill="#ffffff", tsize=8.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.06",
                                lw=1.2, ec=edge, fc=fill))
    ax.text(x + w / 2, y + h * (0.62 if sub else 0.5), title, ha="center", va="center", fontsize=tsize,
            color=INK, weight="bold")
    if sub:
        ax.text(x + w / 2, y + h * 0.3, sub, ha="center", va="center", fontsize=6.6, color=MUTED)


def arrow(ax, a, b, color=INK, style="-|>", ls="-", lw=1.1):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style, mutation_scale=9, color=color, lw=lw, ls=ls))


# ------------------------------------------------------------ architecture
fig, ax = plt.subplots(figsize=(9, 5.4))
ax.set_xlim(0, 9); ax.set_ylim(0, 5.4); ax.axis("off")
ax.text(0.1, 5.2, "Smart Battery Leak and Anomaly Sentinel: system architecture (firmware v2)", fontsize=10, weight="bold")
for i, (t, s, c) in enumerate([("MQ-135", "VOC / gas, analog\n5 V heater, 15k/10k divider", BLUE),
                                ("FSR-402", "case swelling, analog\ndivider with 10k", ORANGE),
                                ("DS18B20", "temperature, 1-Wire\n4.7k pull-up, 11-bit", AQUA)]):
    box(ax, 0.2, 3.7 - i * 1.25, 1.9, 0.95, t, s, edge=c)
    arrow(ax, (2.1, 4.17 - i * 1.25), (2.75, 4.17 - i * 1.25), color=c)
ax.add_patch(FancyBboxPatch((2.75, 1.05), 3.5, 3.85, boxstyle="round,pad=0.02,rounding_size=0.08", lw=1.2,
                            ec=INK, fc="#f6f6f3"))
ax.text(4.5, 4.7, "ESP32-WROOM-32 (1 Hz loop)", ha="center", fontsize=8.5, weight="bold")
box(ax, 2.95, 3.75, 3.1, 0.75, "Read", "GPIO34 / GPIO35 (ADC1, 11 dB, 16x avg), GPIO4", tsize=8)
box(ax, 2.95, 2.8, 3.1, 0.75, "detector.h", "Welford quiet window, EW baseline, z, fusion S", tsize=8)
box(ax, 2.95, 1.85, 3.1, 0.75, "State machine", "QUIET, NORMAL, WARN, ALARM\ndebounce and hysteresis", tsize=8)
box(ax, 2.95, 1.2, 3.1, 0.5, "LittleFS event log (CSV)", "", tsize=7.5)
arrow(ax, (4.5, 3.75), (4.5, 3.55)); arrow(ax, (4.5, 2.8), (4.5, 2.6)); arrow(ax, (4.5, 1.85), (4.5, 1.7))
# alarm path
box(ax, 6.9, 3.7, 1.9, 0.95, "Local alarm path", "buzzer GPIO25, RGB LED\nno network dependency", edge=RED)
box(ax, 6.9, 2.45, 1.9, 0.95, "OLED SSD1306", "I2C 0x3C, status + z", edge=MUTED)
box(ax, 6.9, 1.2, 1.9, 0.95, "Observers (optional)", "Soft-AP dashboard (SSE)\nCSV download, MQTT", edge=VIOLET)
arrow(ax, (6.05, 2.22), (6.9, 4.17), color=RED, lw=1.5)
arrow(ax, (6.05, 2.22), (6.9, 2.92), color=MUTED)
arrow(ax, (6.05, 2.22), (6.9, 1.67), color=VIOLET, ls="--")
box(ax, 0.2, 0.15, 2.4, 0.65, "BOOT button GPIO0", "short: mute 60 s, long: re-baseline", edge=MUTED)
arrow(ax, (2.6, 0.48), (2.95, 1.45), color=MUTED)
ax.text(3.0, 0.35, "Solid red arrow: safety-critical path, serviced every loop pass before any network call.\n"
        "Dashed: best-effort observers; a Wi-Fi failure cannot delay or suppress the alarm.", fontsize=7, color=MUTED)
fig.savefig("architecture.png", dpi=220, bbox_inches="tight"); plt.close(fig)

# ------------------------------------------------------------ wiring
fig, ax = plt.subplots(figsize=(9, 5.6))
ax.set_xlim(0, 9); ax.set_ylim(0, 5.6); ax.axis("off")
ax.text(0.1, 5.4, "Wiring (ESP32-WROOM-32 DevKit, breadboard). All analog inputs on ADC1.", fontsize=10, weight="bold")
ax.add_patch(FancyBboxPatch((3.6, 0.7), 1.8, 4.3, boxstyle="round,pad=0.02", lw=1.4, ec=INK, fc="#f6f6f3"))
ax.text(4.5, 4.8, "ESP32 DevKit", ha="center", weight="bold")
pins_l = [("5V / VIN", 4.4), ("3V3", 4.0), ("GPIO34 (ADC1_CH6)", 3.4), ("GPIO35 (ADC1_CH7)", 2.7), ("GPIO4", 2.0), ("GND", 1.1)]
pins_r = [("GPIO21 SDA", 4.3), ("GPIO22 SCL", 3.9), ("GPIO25", 3.2), ("GPIO26", 2.6), ("GPIO27", 2.2), ("GPIO13", 1.8), ("GPIO0 (BOOT)", 1.2)]
for t, y in pins_l:
    ax.text(3.65, y, t, fontsize=6.8, va="center")
for t, y in pins_r:
    ax.text(5.35, y, t, fontsize=6.8, va="center", ha="right")
def wire(pts, c):
    xs, ys = zip(*pts); ax.plot(xs, ys, color=c, lw=1.3, solid_capstyle="round")
# MQ-135
box(ax, 0.1, 3.95, 1.5, 0.75, "MQ-135 module", "VCC 5 V, AO, GND", edge=BLUE)
wire([(1.6, 4.5), (3.6, 4.4)], RED)
ax.text(0.15, 3.25, "AO -- 15k --+-- GPIO34\n            10k\n            GND", fontsize=6.6, color=BLUE, family="monospace")
wire([(1.6, 4.1), (2.6, 4.1), (2.6, 3.4), (3.6, 3.4)], BLUE)
# FSR
box(ax, 0.1, 2.35, 1.5, 0.75, "FSR-402", "3V3 -> FSR -> node", edge=ORANGE)
ax.text(1.75, 2.25, "node -- GPIO35\nnode -- 10k -- GND", fontsize=6.6, color=ORANGE, family="monospace")
wire([(1.6, 2.7), (3.6, 2.7)], ORANGE)
# DS18B20
box(ax, 0.1, 1.25, 1.5, 0.75, "DS18B20 probe", "red 3V3, black GND", edge=AQUA)
ax.text(1.75, 1.45, "yellow DQ -- GPIO4\nDQ -- 4.7k -- 3V3", fontsize=6.6, color=AQUA, family="monospace")
wire([(1.6, 1.8), (2.6, 1.8), (2.6, 2.0), (3.6, 2.0)], AQUA)
# right side
box(ax, 7.1, 3.75, 1.7, 0.75, "OLED SSD1306", "VCC 3V3, GND", edge=MUTED)
wire([(5.4, 4.3), (7.1, 4.3)], MUTED); wire([(5.4, 3.9), (7.1, 3.9)], MUTED)
box(ax, 7.1, 2.9, 1.7, 0.6, "Active buzzer", "+ GPIO25, - GND", edge=RED)
wire([(5.4, 3.2), (7.1, 3.2)], RED)
box(ax, 7.1, 1.6, 1.7, 1.05, "RGB LED (CC)", "R 330R, G 100R, B 100R\ncommon to GND", edge=VIOLET)
for y in (2.6, 2.2, 1.8):
    wire([(5.4, y), (7.1, y if y > 1.9 else 1.9)], VIOLET)
ax.text(5.6, 0.9, "BOOT button already on board (GPIO0 to GND)", fontsize=6.6, color=MUTED)
ax.text(0.1, 0.35, "Never connect MQ-135 AO directly: the module output can approach 5 V; the ESP32 pin is 3.3 V.\n"
        "Measured AO is scaled by 0.4 (10/(15+10)); firmware works in pin millivolts and relative z-scores, not ppm.",
        fontsize=7, color=MUTED)
fig.savefig("wiring.png", dpi=220, bbox_inches="tight"); plt.close(fig)

# ------------------------------------------------------------ state machine
fig, ax = plt.subplots(figsize=(8, 3.4))
ax.set_xlim(0, 8); ax.set_ylim(-0.3, 3.1); ax.axis("off")
S = {"QUIET": (0.2, 1.3, "#3d6fb6"), "NORMAL": (2.2, 1.3, AQUA), "WARN": (4.4, 2.1, YEL), "ALARM": (6.3, 1.3, RED)}
for k, (x, y, c) in S.items():
    box(ax, x, y, 1.4, 0.7, k, edge=c, tsize=9)
arrow(ax, (1.6, 1.65), (2.2, 1.65)); ax.text(1.6, 1.85, "90 samples", fontsize=6.5)
arrow(ax, (3.4, 2.0), (4.4, 2.4)); ax.text(3.0, 2.55, "S >= 2.0 for 3", fontsize=6.5)
arrow(ax, (5.8, 2.4), (6.6, 2.0)); ax.text(5.9, 2.55, "S >= 3.5 for 3", fontsize=6.5)
arrow(ax, (3.6, 1.45), (6.3, 1.45)); ax.text(3.9, 1.18, "S >= 3.5, or z_gas > 3 and z_force > 3, for 3", fontsize=6.5)
arrow(ax, (6.3, 1.75), (3.6, 1.75), style="-|>", ls="--", color=MUTED)
ax.text(4.2, 1.85, "S < 1.5 for 10", fontsize=6.5, color=MUTED)
arrow(ax, (4.6, 2.1), (3.4, 1.95), ls="--", color=MUTED)
ax.add_patch(FancyArrowPatch((7.0, 1.3), (0.9, 1.3), connectionstyle="arc3,rad=-0.25", arrowstyle="-|>",
                             mutation_scale=9, color=MUTED, lw=1, ls=":"))
ax.text(2.9, -0.15, "long press BOOT (>= 3 s): re-baseline from any state", fontsize=6.5, color=MUTED)
fig.savefig("state_machine.png", dpi=220, bbox_inches="tight"); plt.close(fig)
print("ok")
