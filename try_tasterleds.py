# Bibliotheken laden
from gpiozero import Button, LED, MotionSensor
from time import sleep
import random
from signal import pause
import time
import datetime

pin_led_red  = 22 # 15
pin_led_green  = 17 # 11
pin_led_yellow  = 27 #13
pin_btn_blue = 10 # 19
pin_btn_green = 9 # 21
pin_motion_sensor = 23 # 16

led_alarm = LED(pin_led_red)
led_motion = LED(pin_led_yellow)
led_active = LED(pin_led_green)
btn_detection = Button(pin_btn_green)
btn_debug = Button(pin_btn_blue)
motion_sensor = MotionSensor(pin_motion_sensor, threshold  = 0.3)

do_detect = False
repeat = True

def pressed_btn_debug():
	global repeat
	print("BTN Debug pressed!")
	debug()
	repeat = False
	
def debug():
	print("LED Green/Detected %s Yellow/Motion %s Red/Alarm %s do_detect %s repeat:%s"  % ( led_active.is_lit, led_motion.is_lit, led_alarm.is_lit, do_detect, repeat ))
	#print("LED Yellow/Motion %s"  % ( led_motion.is_lit))
	#print("LED Red/Alarm %s"  % ( led_alarm.is_lit))
	#print("Button Green/Detection %s" % (btn_detection.is_pressed))
	#print("Button Blue/Debug %s"  % ( btn_debug.is_pressed))


def pressed_btn_detection():
	global do_detect
	print("BTN Detection pressed!")
	do_detect = not do_detect
	if do_detect:
		led_active.on()
		led_motion.off()
	else:
		led_active.off()
		led_motion.off()
		

btn_detection.when_pressed = pressed_btn_detection
btn_debug.when_pressed = pressed_btn_debug

#while (repeat):
#	debug()
#	led_motion.blink()
#	sleep(3)
	
	

while True:
	if do_detect:
		motion_sensor.wait_for_motion(1)
		has_motion = motion_sensor.motion_detected
		ts = time.time()
		timed = datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S')
		print("Motion detected: %s %s" % (has_motion, timed))
		if has_motion:
			led_motion.on()
			sleep(0.5)
		else:
			led_motion.off()
	else:
		ts = time.time()
		timed = datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S')
		print("Waiting. %s" %timed)
		debug()
		sleep(1)
	
	
pause();
	
