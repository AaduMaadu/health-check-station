# main.py

import time
import json
import adafruit_dht
import board
import uuid
from gpiozero import LED, Button
from tinydb import TinyDB
from aws_mqtt_handler import setup_mqtt, publish_data, get_response, on_message_received
import collectFaces

# GPIO setup
dht_device = adafruit_dht.DHT11(board.D16)
button = Button(21)
led1 = LED(27)  # Stall and Success
led2 = LED(17)  # Fail
led3 = LED(22)  # Button status

# User and DB
userId = "IoTUser1"

db = TinyDB('db.json')

# MQTT
mqtt_connection = setup_mqtt()
response = None
led3.on()

def getDHTData():
    try:
        temp_c = dht_device.temperature
        temp_f = temp_c * (9 / 5) + 32
        print("Temp: {:.1f} F".format(temp_f))
        return temp_f
    except RuntimeError as err:
        print("Sensor error:", err.args[0])
        return None


while True:
    if button.is_pressed:
        print("Button pressed.")
        led3.off()
        sessionId = uuid.uuid4()
        userId = str(collectFaces.classify(True))
        print(userId)
        
        if userId == 0:
            print("Invalid user!")
            break

        # Stall indicator (blink)
        for _ in range(5):
            led1.on()
            temp = getDHTData()
            db.insert({'temp': temp, 'userId': userId}) # Save to DB
            publish_data(mqtt_connection, userId, temp, sessionId) # Publish to AWS
            time.sleep(0.5)
            led1.off()
            time.sleep(0.5)

        # Wait for response
        for i in range(5):
            response = get_response()
            
            if response is not None:
                parsed = json.loads(response)
                output = parsed.get("Output")
                break
                
            print(f"No response, attemptting again {i}")
            led2.on()
            time.sleep(0.5)
            led2.off()

        if output == "1":
            print(f"Check in for Aadesh was SUCCESSFUL")
            led1.on()
            time.sleep(5)
            led1.off()

        elif output == "2":
            print(f"Check in for Brendan was SUCCESSFUL")
            led1.on()

        elif output == "3":
            print(f"Check in for Om was SUCCESSFUL")
            led1.on()

        else:
            print(f"FAILED to authenticate user: {userId}")
            led2.on()

    time.sleep(1)
