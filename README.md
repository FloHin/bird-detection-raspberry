# About

This project is meant to run on a Raspberry Pi (implemented and tested on Zero 2),
to detect birds and inform them and yourself about their presence via various output devices.

The whole project started as I had too much time, wanted to assemble some electronics
again and pigeons shit on my balcony whenever I was not looking.


# Prepare and Install

## Requirements

Python, python env, and tensorflow lite.

* install python 
* install python raspberry packages (see ``installs.bash``)
* setup a python env
* activate that penv
* install tensorflow-lite!!

See the following tutorials to install tensorflow lite:
https://github.com/EdjeElectronics/TensorFlow-Lite-Object-Detection-on-Android-and-Raspberry-Pi/blob/master/deploy_guides/Raspberry_Pi_Guide.md

*NOTE*: Only install tensorflow-lite and opencv of Section 1.
You dont need to install the Coral USB or USB TPU Object Detection, as this project is run only on Rasbperry without Coral.

This source code is adapted to NOT use Coral but rather run the model on the raspberry itself,
which works fast enough (20-40ms).

## Update python requirements

pip freeze > requirements.txt

## Prepare .env

If you want to use telegram to send a message in case of rogue birds,
create an .env file and add your TELEGRAM_API_KEYS

```
TELEGRAM_API_BOT=xxxx
TELEGRAM_API_USER_ID=yyyy
```

## Fetch a tflite model

save in a new folder "Sample_TFLite_model" and put the detect.tflite and labelmap.txt inside.


# Hardware setup

## Shopping list

* Raspberry Pi Zero 2 W - Light Starter Kit
* Raspberry Pi NoIR Camera Module 8MP v2 https://www.berrybase.at/en/detail/019234a3968872ec89a77444cef5b750
* HC-SR501 PIR Sensor: motion detection https://www.berrybase.at/en/detail/019234a3cbc271d2925d9ab0c99dcc62
* (optional) Camera V2 Zero 2 connector: https://www.berrybase.at/en/detail/019234a5c109700ba9d92232c5db89db
* some kind of charger: https://www.berrybase.at/en/detail/019234a4efb573119f59a265b591a7e4
* 3 different color leds
* 3 different push buttons
* 3 220 Ohm resistors 
* 1 to 2 breadboards
* A buzzer (had a included one here: https://www.berrybase.at/en/detail/019234a383c87199b02e80cdd13295f0)

I just use this: https://www.berrybase.at/en/detail/019234a383c87199b02e80cdd13295f0

TODO: add an image or plan

# Verify and test

See the python code and a plan of the Raspberry PIN setup:
```
# constants for GPIO pins
PIN_LED_RED  = 22 # 15
PIN_LED_GREEN  = 17 # 11
PIN_LED_YELLOW  = 27 #13
PIN_BTN_BLUE = 10 # 19
PIN_BTN_GREEN = 9 # 21
PIN_MOTION_SENSOR = 23 # 16
PIN_BUZZER = 5 #29
```

Use the resistors chained before the LEDs.
Connect everything else to the

# Verify and test

The following tools can be used to test your hardware setup

## try_gpio.py

Run this first to see if you LEDs, motion sensor and buzzer are working.

* All LEDS should lighten up.
* Buzzer should play one A4
* PIR activates on motion and plays three sounds on the buzzer

Find out what your buzzer can do:
```
buzzer = TonalBuzzer(PIN_BUZZER)
buzzer.play("A4")

print("highest: %s" % buzzer.max_tone)
```

## try_button_leds.py

Run this first to see if your push buttons are connected correctly

## try_telegram.py

Set in the .env file:

```
TELEGRAM_API_BOT=xxxx
TELEGRAM_API_USER_ID=yyyy
```

and run that script. You should receive a message 

# RUN!

start the ``detect_birds.py`` on your commandline.

Run the script next to its needed tflite model:
```
MODEL_NAME = "Sample_TFLite_model"
GRAPH_NAME = "detect.tflite"
LABELMAP_NAME = "labelmap.txt"
```

**Attention**! There two modes to start the script

1. with UI for debug reasons which NEEDS an X11 ready to show the camera view
2. headless, without UI, as the script which can run from a terminal or a crontab

## arguments

* --threshold 0.5: Minimum confidence threshold for displaying detected objects. defaults to 0.5
* --resolution 1280x720: Desired webcam resolution in WxH. If the webcam does not support the resolution entered, errors may occur. defaults to 1280x720
* --motion-range 0.3: Sets the threshold for the motion sensor
* --with-ui: Starts the script assuming it can run in a X11 context. Will fail when started per SSH terminal.
