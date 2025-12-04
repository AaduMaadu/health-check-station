# main.py
# Some ports need to import 'sleep' from 'time' module
import time
import board
import busio
import sys

from max30102 import MAX30102, MAX30105_PULSE_AMP_MEDIUM
from hrcalc import HeartRateMonitor
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from db_models import SensorReading
from gpiozero import LED

def main():
    # I2C software instance
    i2c=busio.I2C(scl=board.SCL, sda=board.SDA) # Fast: 400kHz, slow: 100kHz
    
    while not i2c.try_lock():
        pass

    # Examples of working I2C configurations:
    # Board             |   SDA pin  |   SCL pin
    # ------------------------------------------
    # ESP32 D1 Mini     |   22       |   21
    # TinyPico ESP32    |   21       |   22
    # Raspberry Pi Pico |   16       |   17
    # TinyS3			|	 8		 |    9

    # Sensor instance
    sensor = MAX30102(i2c=i2c)  # An I2C instance is required
    red_buf, ir_buf = [], []

    # Scan I2C bus to ensure that the sensor is connected
    if sensor.i2c_address not in i2c.scan():
        print("Sensor not found.")
        return
    elif not (sensor.check_part_id()):
        # Check that the targeted sensor is compatible
        print("I2C device ID not corresponding to MAX30102 or MAX30105.")
        return
    else:
        print("Sensor connected and recognized.")

    # It's possible to set up the sensor at once with the setup_sensor() method.
    # If no parameters are supplied, the default config is loaded:
    # Led mode: 2 (RED + IR)
    # ADC range: 16384
    # Sample rate: 400 Hz
    # Led power: maximum (50.0mA - Presence detection of ~12 inch)
    # Averaged samples: 8
    # pulse width: 411
    print("Setting up sensor with default configuration.", '\n')
    sensor.setup_sensor()

    # It is also possible to tune the configuration parameters one by one.
    # Set the sample rate to 400: 400 samples/s are collected by the sensor
    sensor_sample_rate = 800
    sensor.set_sample_rate(sensor_sample_rate)
    # Set the number of samples to be averaged per each reading
    sensor_fifo_average = 8
    sensor.set_fifo_average(sensor_fifo_average)
    # Set LED brightness to a medium value
    sensor.set_active_leds_amplitude(MAX30105_PULSE_AMP_MEDIUM)
    # Expected acquisition rate: 400 Hz / 8 = 50 Hz
    actual_acquisition_rate = int(sensor_sample_rate / sensor_fifo_average)

    time.sleep(1)

    # The readTemperature() method allows to extract the die temperature in
    print("Reading temperature in F.", '\n')
    print((sensor.read_temperature() * 1.8))

    # Initialize the heart rate monitor
    hr_monitor = HeartRateMonitor(
        # Select a sample rate that matches the sensor's acquisition rate
        sample_rate=actual_acquisition_rate,
        # Select a significant window size to calculate the heart rate (2-5 seconds)
        window_size=int(actual_acquisition_rate * 3),
    )

    # Setup to calculate the heart rate every 2 seconds
    hr_compute_interval = 2  # seconds

    # Select whether to compute the acquisition frequency or not
    compute_frequency = False

    print("Starting data acquisition from RED & IR registers...", '\n')
    time.sleep(1)

    t_start = round(time.monotonic_ns()/1000) # Starting time of the acquisition in microsecond
    t_ref = t_start # Reference time
    samples_n = 0  # Number of samples that have been collected
    finger_detected = False
    heart_rate = None
    count = 0
    sample_size = 10

    USER_NAME = "Aadesh"

    # connect to database
    engine = create_engine("sqlite:///sensor_data.db")
    Session = sessionmaker(bind=engine)
    session = Session()

    ledG = LED(27)  # Stall and Success
    ledR = LED(17)  # Fail

    while True:
        # The check() method has to be continuously polled, to check if
        # there are new readings into the sensor's FIFO queue. When new
        # readings are available, this function will put them into the storage.
        sensor.check()

        # Check if the storage contains available samples
        if sensor.available():
            # Access the storage FIFO and gather the readings (integers)
            red_reading = sensor.pop_red_from_storage()
            ir_reading = sensor.pop_ir_from_storage()

            # Add the IR reading to the heart rate monitor
            # Note: based on the skin color, the red, IR or green LED can be used
            # to calculate the heart rate with more accuracy.
            if (red_reading > 5000):
                hr_monitor.add_sample(ir_reading)
                finger_detected = True
            else:
                finger_detected = False
            
            # if (red_reading > 5000):
            #     red_buf.append(red_reading)
            #     ir_buf.append(ir_reading)
            # else:
            #     print("Finger not detected")

            # if len(red_buf) >= 2000:
            #     hr, spo2 = calc_hr_and_spo2(ir_buf, red_buf)
            #     if hr is not None and spo2 is not None:
            #         print("HR: ", hr, "SpO2: ", spo2)
            #     else:
            #         print("HR: ", hr, "SpO2: Invalid")

            # Print the acquired data (so that it can be plotted with a Serial Plotter)
            #print(red_reading, ",", ir_reading)

            # Compute the real frequency at which we receive data
            if compute_frequency:
                if round(time.monotonic_ns()/1000)-t_start >= 999999:
                    f_HZ = samples_n
                    samples_n = 0
                    print("acquisition frequency = ", f_HZ)
                    t_start = round(time.monotonic_ns()/1000)
                else:
                    samples_n = samples_n + 1

        # Periodically calculate the heart rate every `hr_compute_interval` seconds
        if round(time.monotonic_ns()/1000) - t_ref > (hr_compute_interval*1_000_000):
            # Calculate the heart rate
            if finger_detected:
                heart_rate = hr_monitor.calculate_heart_rate()
                body_temp = (sensor.read_temperature() * 1.8) + 32 + 12.5
            else:
                print("Finger not detected")
                heart_rate = None

            if heart_rate is not None:
                ledG.on()
                print("Heart Rate: {:.0f} BPM".format(heart_rate))
                print("Body Temp: {:.1f} F".format(body_temp))

                # create data object instance
                reading = SensorReading (
                   user_name=USER_NAME, 
                   bpm = float("{:.1f}".format(heart_rate)),
                   temp_f = float("{:.1f}".format(body_temp))
                )
                session.add(reading)
                session.commit()
                count = count + 1
                if count >= sample_size:
                    print("Successfully collected %d measurements. Closing script... " %sample_size)
                    sys.exit()
                time.sleep(0.5)
                ledG.off()
            else:
                ledR.on()
                print("Not enough data to calculate heart rate")
                time.sleep(0.5)
                ledR.off()
            # Reset the reference time
            t_ref = round(time.monotonic_ns()/1000)


if __name__ == '__main__':
	# Check if the module is available in memory
    main()
