import network
from machine import Pin, ADC
import utime
import dht
from microdot import Microdot, Response
from config import *

Response.default_content_type = 'text/html'

# WiFi Setup
ssid = config["wlan_ssid"]
password = config["wlan_pwd"]

wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(ssid, password)

print("Connecting to WiFi...")
while not wlan.isconnected():
    utime.sleep(1)

ip = wlan.ifconfig()[0]
print("Connected. IP address:", ip)
print(f"Plant Health Monitor: http://{ip}/")

# Pin setup
dht_sensor = dht.DHT11(Pin(15))
soil_sensor = ADC(Pin(27))
light_sensor = ADC(Pin(28))

# LEDs
led_green = Pin(18, Pin.OUT)
led_red = Pin(19, Pin.OUT)

# Sensor read functions
def read_soil():
    try:
        return soil_sensor.read_u16()
    except:
        return 0

def read_light():
    try:
        return light_sensor.read_u16()
    except:
        return 0

def read_dht():
    try:
        dht_sensor.measure()
        return dht_sensor.temperature(), dht_sensor.humidity()
    except:
        return 0, 0

# Load HTML file
def load_html(filename):
    try:
        with open(filename, "r") as f:
            return f.read()
    except:
        return f"<h1>Error loading {filename}</h1>"

# Create Microdot app
app = Microdot()

# Plant selection page
@app.route("/", methods=["GET"])
def select_page(request):
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Select Plant</title>
        <style>
            body { font-family: Arial; background: white; text-align: center; padding-top: 100px; }
            select, button { font-size: 18px; padding: 10px; margin: 10px; }
        </style>
    </head>
    <body>
        <h1>🌿 Select Your Plant 🌿</h1>
        <form action="/plant" method="get">
            <select name="plant">
                <option value="birds_nest">Bird’s Nest Fern</option>
                <option value="tree_fern">Tree Fern</option>
                <option value="satin_pothos">Satin Pothos</option>
                <option value="maidenhair_fern">Maidenhair Fern</option>
            </select><br>
            <button type="submit">View Plant</button>
        </form>
    </body>
    </html>
    """
    return Response(html)

# Plant page
@app.route("/plant")
def plant_page(request):
    plant = request.args.get("plant", "birds_nest")
    return plant_monitor(request, plant)

# Plant monitoring function
def plant_monitor(request, plant):
    # Plant-specific thresholds and HTML file
    if plant == "birds_nest":
        soil_min, soil_max = 26250, 39350
        light_min, light_max = 26250, 39350
        temp_min, temp_max = 18, 24
        hum_min, hum_max = 60, 80
        html_file = "birds_nest.html"
    elif plant == "tree_fern":
        soil_min, soil_max = 28000, 40000
        light_min, light_max = 25000, 42000
        temp_min, temp_max = 16, 22
        hum_min, hum_max = 70, 90
        html_file = "tree_fern.html"
    elif plant == "satin_pothos":
        soil_min, soil_max = 26000, 37000
        light_min, light_max = 30000, 45000
        temp_min, temp_max = 18, 28
        hum_min, hum_max = 40, 60
        html_file = "satin_pothos.html"
    elif plant == "maidenhair_fern":
        soil_min, soil_max = 27000, 38000
        light_min, light_max = 20000, 35000
        temp_min, temp_max = 18, 23
        hum_min, hum_max = 70, 90
        html_file = "maidenhair_fern.html"
    else:
        return Response("<h1>Unknown plant</h1>")

    # Read sensors
    try:
        soil = read_soil()
        light = read_light()
        temp, humidity = read_dht()
    except Exception as e:
        print("Sensor read error:", e)
        return Response("<h1>Sensor read error</h1>")

    # Status messages
    status_messages = []

    if soil <= 20000:
        status_messages.append(("Way Too Wet", "red"))
    elif soil < soil_min:
        status_messages.append(("Too Wet", "yellow"))
    elif soil >= 49200:
        status_messages.append(("Way Too Dry", "red"))
    elif soil > soil_max:
        status_messages.append(("Too Dry", "yellow"))

    if light <= 13150:
        status_messages.append(("Way too little light", "red"))
    elif light < light_min:
        status_messages.append(("Needs more light", "yellow"))
    elif light >= 52450:
        status_messages.append(("Way too much light", "red"))
    elif light > light_max:
        status_messages.append(("Needs shade", "yellow"))

    if temp <= 16:
        status_messages.append(("Way too cold", "red"))
    elif temp < temp_min:
        status_messages.append(("Too cold", "yellow"))
    elif temp >= 28:
        status_messages.append(("Way too hot", "red"))
    elif temp > temp_max:
        status_messages.append(("Too hot", "yellow"))

    if status_messages:
        status = " | ".join([f'<span class="{c}">{t}</span>' for t, c in status_messages])
        color = "red" if any(c=="red" for _,c in status_messages) else "yellow"
    else:
        status = '<span class="green">Plant is healthy</span>'
        color = "green"

    if color == "red":
        led_red.on()
        led_green.off()
    elif color == "yellow":
        led_red.on()
        led_green.on()
    elif color == "green":
        led_red.off()
        led_green.on()

    # Load the plant-specific HTML file
    html_template = load_html(html_file)
    html = html_template.format(
        soil=soil,
        light=light,
        temp=temp,
        humidity=humidity,
        status=status,
        color=color,
        soil_min=soil_min,
        soil_max=soil_max,
        light_min=light_min,
        light_max=light_max,
        temp_min=temp_min,
        temp_max=temp_max,
        hum_min=hum_min,
        hum_max=hum_max
    )
    return Response(html)

# Run server
app.run(host='0.0.0.0', port=80)
