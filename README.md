# BJT Calculator

    pip install -r requirements.txt
    streamlit run main.py

## Adding your schematics
Copy each image into `schematics/amplifier/` under these names (.png, .jpg or .jpeg):

- CE_NPN_Fixed_Bias
- CE_NPN_Fixed_Bias_Emitter_Resistor
- CE_NPN_Collector_Feedback_Bias
- CE_NPN_Collector_Feedback_Emitter_Resistor
- CE_NPN_Voltage_Divider_Bias
- CE_NPN_Voltage_Divider_Emitter_Resistor
- CE_PNP_Fixed_Bias
- CE_PNP_Fixed_Bias_Emitter_Resistor
- CE_PNP_Collector_Feedback_Bias
- CE_PNP_Collector_Feedback_Emitter_Resistor
- CE_PNP_Voltage_Divider_Bias
- CE_PNP_Voltage_Divider_Emitter_Resistor

## Status
- One page: a mind map (Calculator → biasing method → NPN/PNP) with the circuit section appearing beneath it.
- Done: menu, common emitter selection, input overlay, input validation.
- Done: operating region chart (VCE vs IC with the DC load line, IB curves at 0.5 to 2 times IB, and the Q-point).
  The numbers come from `calculations/chart.py`; the drawing is `components/chart/index.html`.
- Calculating: common emitter fixed bias, NPN and PNP, both on the DC sheet with the region check.
  The PNP circuit has its emitter at ground and a −VCC rail: enter VCC and VEB as positive numbers.
- Calculating: common emitter collector feedback bias, NPN (DC sheet). RC carries IE, so its chart line is IC ≈ IE.
  With VBE above 0.2 V this circuit cannot reach saturation, so it always reads Active (or Cutoff).
- Waiting: the other images (box positions go in `components/layouts.json`) and equations
  (`calculations/amplifier.py`).
- Later: switch, operating region checker, other configurations, bypass capacitor option.
