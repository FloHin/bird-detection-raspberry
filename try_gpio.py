# Bibliotheken laden
from gpiozero import LED, Buzzer
from time import sleep
import time
import datetime
from gpiozero import MotionSensor
from gpiozero import TonalBuzzer
from gpiozero.tones import Tone

pin_led_red  = 22 # 15
pin_led_green  = 17 # 11
pin_led_yellow  = 27 #13
pin_btn_blue = 10 # 19
pin_btn_green = 9 # 21
PIN_BUZZER = 5 #29

# Initialisierung von GPIO17 als LED (Ausgang)
led1 = LED(pin_led_green)
led1.on()
led2 = LED(pin_led_yellow)
led2.on()
led3 = LED(pin_led_red)
led3.on()

# 5 Sekunden warten
sleep(3)

# LED ausschalten
led1.off()

buzzer = TonalBuzzer(PIN_BUZZER)
buzzer.play("A4")

print("highest: %s" % buzzer.max_tone)

def buzz():
	buzzer.play("A5")
	sleep(1)
	buzzer.play("F4")
	sleep(1)
	buzzer.play("D4")
	sleep(1)
	buzzer.stop()
			
buzz()

pir = MotionSensor(23)
pir.wait_for_motion()
print("Motion detected!")
while True:
	pir.wait_for_motion()
	ts = time.time()
	timed = datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S')
	print("Motion detected. %s" %timed)
	buzzer.play("A5")
	sleep(0.2)
	buzzer.stop()