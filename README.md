# Drone Show Illusion

Turns a photo into a high-clarity night-sky **drone light show illusion**:
- `make_drone_show.py` — samples sharpened LED drone points from an input image and generates:
  - `drone_show_illusion.png` — high-resolution (`1800 × 2400`) static night-sky render with city skyline and water reflection
  - `drone_show.html` — interactive HTML5 Canvas animation where drones launch into formation, with **Replay Launch**, **Scatter / Reform**, **Try Another Photo**, and **Save PNG** controls

## Usage

```bash
pip install pillow
python make_drone_show.py
```

Then open `drone_show.html` in any browser.
