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

led1 = LED(pin_led_green)
led1.on()
led2 = LED(pin_led_yellow)
led2.on()
led3 = LED(pin_led_red)
led3.on()

sleep(3)

led1.off()
led2.off()
led3.off()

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

while True:
	led1.on()
	pir.wait_for_motion(5)
	led1.off()
	led2.on()
	ts = time.time()
	timed = datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S')
	print("Motion detected. %s value=%s" % (timed, pir.value))
	if pir.value > 0.5:
		led3.on()
	sleep(0.5)
	led2.off()
	led3.off()