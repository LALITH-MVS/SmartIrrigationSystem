from flask import Flask, request, jsonify, render_template
import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl
from google import genai

# 🔑 ===============================
# 👉 PASTE YOUR GEMINI API KEY HERE
# ===============================
client = genai.Client(api_key="AIzaSyA5dLQ2xeE4PuFnP0SnqjAZw9cQpzzvvcw")

app = Flask(__name__)

# -----------------------------
# STORE LAST PREDICTION (IMPORTANT)
# -----------------------------
last_prediction = {}

# -----------------------------
# INPUT VARIABLES
# -----------------------------
soil = ctrl.Antecedent(np.arange(0, 101, 1), 'soil')
temp = ctrl.Antecedent(np.arange(0, 51, 1), 'temp')
humidity = ctrl.Antecedent(np.arange(0, 101, 1), 'humidity')
rain = ctrl.Antecedent(np.arange(0, 2501, 1), 'rain')

irrigation = ctrl.Antecedent(np.arange(0, 4, 1), 'irrigation')

# OUTPUT
water = ctrl.Consequent(np.arange(0, 61, 1), 'water')

# -----------------------------
# MEMBERSHIP FUNCTIONS
# -----------------------------
soil['low'] = fuzz.trimf(soil.universe, [0, 0, 40])
soil['medium'] = fuzz.trimf(soil.universe, [30, 50, 70])
soil['high'] = fuzz.trimf(soil.universe, [60, 100, 100])

temp['cool'] = fuzz.trimf(temp.universe, [0, 0, 25])
temp['normal'] = fuzz.trimf(temp.universe, [20, 30, 40])
temp['hot'] = fuzz.trimf(temp.universe, [35, 50, 50])

humidity['low'] = fuzz.trimf(humidity.universe, [0, 0, 40])
humidity['medium'] = fuzz.trimf(humidity.universe, [30, 50, 70])
humidity['high'] = fuzz.trimf(humidity.universe, [60, 100, 100])

rain['low'] = fuzz.trimf(rain.universe, [0, 0, 800])
rain['medium'] = fuzz.trimf(rain.universe, [500, 1200, 1800])
rain['high'] = fuzz.trimf(rain.universe, [1500, 2500, 2500])

# Irrigation Type
irrigation['rainfed'] = fuzz.trimf(irrigation.universe, [0, 0, 1])
irrigation['canal'] = fuzz.trimf(irrigation.universe, [1, 1, 2])
irrigation['sprinkler'] = fuzz.trimf(irrigation.universe, [2, 2, 3])
irrigation['drip'] = fuzz.trimf(irrigation.universe, [3, 3, 3])

water['low'] = fuzz.trimf(water.universe, [0, 0, 20])
water['medium'] = fuzz.trimf(water.universe, [15, 30, 45])
water['high'] = fuzz.trimf(water.universe, [40, 60, 60])

# -----------------------------
# RULES
# -----------------------------
rules = [

# -----------------------------
# SOIL + TEMP (Core)
# -----------------------------
ctrl.Rule(soil['low'] & temp['hot'], water['high']),
ctrl.Rule(soil['low'] & temp['normal'], water['high']),
ctrl.Rule(soil['low'] & temp['cool'], water['medium']),

ctrl.Rule(soil['medium'] & temp['hot'], water['medium']),
ctrl.Rule(soil['medium'] & temp['normal'], water['medium']),
ctrl.Rule(soil['medium'] & temp['cool'], water['low']),

ctrl.Rule(soil['high'], water['low']),

# -----------------------------
# SOIL + HUMIDITY
# -----------------------------
ctrl.Rule(soil['low'] & humidity['low'], water['high']),
ctrl.Rule(soil['medium'] & humidity['medium'], water['medium']),
ctrl.Rule(soil['high'] & humidity['high'], water['low']),

# -----------------------------
# RAINFALL IMPACT
# -----------------------------
ctrl.Rule(rain['low'], water['high']),
ctrl.Rule(rain['medium'], water['medium']),
ctrl.Rule(rain['high'], water['low']),

# -----------------------------
# HUMIDITY IMPACT
# -----------------------------
ctrl.Rule(humidity['low'], water['high']),
ctrl.Rule(humidity['medium'], water['medium']),
ctrl.Rule(humidity['high'], water['low']),

# -----------------------------
# TEMP + HUMIDITY COMBINED
# -----------------------------
ctrl.Rule(temp['hot'] & humidity['low'], water['high']),
ctrl.Rule(temp['cool'] & humidity['high'], water['low']),

# -----------------------------
# IRRIGATION TYPE EFFECT
# -----------------------------
ctrl.Rule(irrigation['drip'], water['low']),
ctrl.Rule(irrigation['sprinkler'], water['medium']),
ctrl.Rule(irrigation['canal'], water['medium']),
ctrl.Rule(irrigation['rainfed'], water['high']),

# -----------------------------
# ADVANCED COMBINATIONS
# -----------------------------
ctrl.Rule(soil['low'] & rain['low'], water['high']),
ctrl.Rule(soil['medium'] & rain['medium'], water['medium']),
ctrl.Rule(soil['high'] & rain['high'], water['low']),

ctrl.Rule(soil['low'] & temp['hot'] & rain['low'], water['high']),
ctrl.Rule(soil['medium'] & temp['normal'] & humidity['medium'], water['medium']),
ctrl.Rule(soil['high'] & humidity['high'] & rain['high'], water['low'])

]

system = ctrl.ControlSystem(rules)

# -----------------------------
# ROUTES
# -----------------------------
@app.route('/')
def home():
    return render_template('file2.html')

@app.route('/predict', methods=['POST'])
def predict():
    global last_prediction

    data = request.json
    sim = ctrl.ControlSystemSimulation(system)

    irrigation_map = {
        "Rainfed": 0,
        "Canal": 1,
        "Sprinkler": 2,
        "Drip": 3
    }

    sim.input['soil'] = float(data['soil'])
    sim.input['temp'] = float(data['temp'])
    sim.input['humidity'] = float(data['humidity'])
    sim.input['rain'] = float(data['rain'])
    sim.input['irrigation'] = irrigation_map[data['irrigation']]

    sim.compute()

    base_minutes = sim.output['water']

    # Crop adjustment
    crop = data['crop']
    crop_factor = {
        "Rice": 1.3,
        "Wheat": 1.0,
        "Maize": 1.1,
        "Cotton": 1.2,
        "Sugarcane": 1.4,
        "Potato": 1.0
    }

    final_minutes = base_minutes * crop_factor.get(crop, 1.0)

    # SAVE FOR CHATBOT
    last_prediction = {
        "soil": data['soil'],
        "temp": data['temp'],
        "humidity": data['humidity'],
        "rain": data['rain'],
        "crop": data['crop'],
        "minutes": round(final_minutes, 2)
    }

    return jsonify({
        "minutes": round(final_minutes, 2)
    })


# @app.route('/list-models')
# def list_models():
#     models = client.models.list()
#     return jsonify([m.name for m in models])

# # -----------------------------
# # ✅ FIXED CHATBOT ROUTE
# # -----------------------------
# # Change this at the top - model is called in the route, so just fix the route below

# @app.route('/chat', methods=['POST'])
# def chat():
#     user_msg = request.json.get('message', '')

#     if not last_prediction:
#         return jsonify({
#             "reply": "⚠️ Please run irrigation prediction first by clicking 'Run Fuzzy Inference'."
#         })

#     context = f"""
#     You are a smart irrigation assistant. Answer clearly and helpfully.

#     Current field conditions:
#     - Soil Moisture: {last_prediction.get('soil')}%
#     - Temperature: {last_prediction.get('temp')}°C
#     - Humidity: {last_prediction.get('humidity')}%
#     - Rainfall: {last_prediction.get('rain')} mm
#     - Crop: {last_prediction.get('crop')}
#     - Recommended Irrigation Time: {last_prediction.get('minutes')} minutes

#     User question: {user_msg}
#     """

#     try:
#         response = client.models.generate_content(
#             model="gemini-2.0-flash",   # ✅ Fixed model name
#             contents=context
#         )
#         reply = response.text  # This works reliably with the new SDK
#         return jsonify({"reply": reply})

#     except Exception as e:
#         print("Gemini ERROR:", str(e))
#         return jsonify({"reply": f"⚠️ AI error: {str(e)}"})

# -----------------------------
# RUN APP
# -----------------------------
if __name__ == '__main__':
    app.run(debug=True)