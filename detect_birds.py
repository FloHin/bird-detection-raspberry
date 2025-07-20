# Bibliotheken laden
from gpiozero import Button, LED, MotionSensor, TonalBuzzer
from time import sleep
import random
from signal import pause
import time
import datetime
import os
import argparse
import cv2
import numpy as np
import sys
from threading import Thread
import importlib.util
from picamera2 import Picamera2
import csv
from dotenv import load_dotenv
import requests

print("Start python...")

load_dotenv()

TELEGRAM_API_BOT = os.getenv('TELEGRAM_API_BOT')
TELEGRAM_API_USER_ID = os.getenv('TELEGRAM_API_USER_ID')

# constants for GPIO pins
PIN_LED_RED = 22  # 15
PIN_LED_GREEN = 17  # 11
PIN_LED_YELLOW = 27  #13
PIN_BTN_BLUE = 10  # 19
PIN_BTN_GREEN = 9  # 21
PIN_MOTION_SENSOR = 23  # 16
PIN_BUZZER = 5  #29

# model constants
MODEL_NAME = "Sample_TFLite_model"
GRAPH_NAME = "detect.tflite"
LABELMAP_NAME = "labelmap.txt"
DATA_DIR = "/home/flo/Desktop/detections"

# Define and parse input arguments
parser = argparse.ArgumentParser()
parser.add_argument('--threshold', help='Minimum confidence threshold for displaying detected objects',
                    default=0.5)
parser.add_argument('--resolution',
                    help='Desired webcam resolution in WxH. If the webcam does not support the resolution entered, errors may occur.',
                    default='1280x720')
parser.add_argument('--motion-range',
                    help='Sets the threshold for the motion sensor',
                    default='0.3')
parser.add_argument('--with-ui',
                    help='Starts the script assuming it can run in a X11 context and show video output',
                    action='store_true')

args = parser.parse_args()
resW, resH = args.resolution.split('x')
IMG_W, IMG_H = int(resW), int(resH)
MIN_CONFIDENCE = float(args.threshold)
motion_range = float(args.motion_range)
with_ui = bool(args.with_ui)

print("Start app...")
print("args:  threshold %s, motion_range %s, with_ui %s, resW %s, resH %s" % (
            MIN_CONFIDENCE, motion_range, with_ui, resW, resH))

class App:

    def __init__(self):
        try:
            self.led_alarm = LED(PIN_LED_RED)
            self.led_motion = LED(PIN_LED_YELLOW)
            self.led_active = LED(PIN_LED_GREEN)
            self.btn_detection = Button(PIN_BTN_GREEN)
            self.btn_debug = Button(PIN_BTN_BLUE)
            self.motion_sensor = MotionSensor(PIN_MOTION_SENSOR, threshold=motion_range)
            self.buzzer = TonalBuzzer(PIN_BUZZER)
            self.do_detect = False
            self.repeat = True
            self.has_motion = False
            self.has_alarm = False
            self.has_solution = False

            self.labels = []
            self.btn_detection.when_pressed = self.pressed_btn_detection
            self.btn_debug.when_pressed = self.pressed_btn_debug
            self.csv_path = os.path.join(DATA_DIR, 'detections_log.csv')
            self._init_csv()
            self.buzz()
        except Exception as e:
            print(f"Error initializing hardware: {e}")
            sys.exit(1)

    def _init_csv(self):
        """Create the CSV file with headers if it doesn't exist."""
        if not os.path.exists(self.csv_path):
            with open(self.csv_path, mode='w', newline='') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(['datetime', 'has_bird', 'has_person', 'has_alarm', 'has_solution'])

    def prepare_tensorflow(self):
        # Import TensorFlow libraries
        # If tflite_runtime is installed, import interpreter from tflite_runtime, else import from regular tensorflow
        try:
            import importlib
            pkg = importlib.util.find_spec('tflite_runtime')
            if pkg:
                from tflite_runtime.interpreter import Interpreter
            else:
                from tensorflow.lite.python.interpreter import Interpreter

            CWD_PATH = os.getcwd()
            PATH_TO_CKPT = os.path.join(CWD_PATH, MODEL_NAME, GRAPH_NAME)
            PATH_TO_LABELS = os.path.join(CWD_PATH, MODEL_NAME, LABELMAP_NAME)
            with open(PATH_TO_LABELS, 'r') as f:
                self.labels = [line.strip() for line in f.readlines()]

            # Have to do a weird fix for label map if using the COCO "starter model" from
            # https://www.tensorflow.org/lite/models/object_detection/overview
            # First label is '???', which has to be removed.
            if self.labels[0] == '???':
                del (self.labels[0])
            print("Model has % labels" % len(self.labels))

            # Load the Tensorflow Lite model.

            print("Load Model %s" % PATH_TO_CKPT)
            self.interpreter = Interpreter(model_path=PATH_TO_CKPT)
            self.interpreter.allocate_tensors()

            # Get model details
            self.model_input_details = self.interpreter.get_input_details()
            self.model_output_details = self.interpreter.get_output_details()
            self.model_height = self.model_input_details[0]['shape'][1]
            self.model_width = self.model_input_details[0]['shape'][2]
            # Get model details

            self.floating_model = (self.model_input_details[0]['dtype'] == np.float32)

            self.model_input_mean = 127.5
            self.model_input_std = 127.5

            # Check output layer name to determine if this model was created with TF2 or TF1,
            # because outputs are ordered differently for TF2 and TF1 models
            outname = self.model_output_details[0]['name']

            if ('StatefulPartitionedCall' in outname):  # This is a TF2 model
                self.model_boxes_idx, self.model_classes_idx, self.model_scores_idx = 1, 3, 0
            else:  # This is a TF1 model
                self.model_boxes_idx, self.model_classes_idx, self.model_scores_idx = 0, 1, 2
        except ImportError as e:
            print(f"Error importing TensorFlow Lite: {e}")
            self.send_message("Pigeon.py crashed with tflite")
            sys.exit(1)
        except Exception as e:
            print(f"Unexpected error preparing TensorFlow: {e}")
            self.send_message("Pigeon.py crashed with tflite")
            sys.exit(1)

    def prepare_camera(self):
        try:
            self.picam2 = Picamera2()
            self.frame_rate_calc = 1
            self.freq = cv2.getTickFrequency()
        except Exception as e:
            print(f"Error initializing camera: {e}")
            self.send_message("Pigeon.py crashed with camera")
            sys.exit(1)

    def pressed_btn_debug(self):
        print("BTN Debug pressed!")
        self.debug()
        self.repeat = False

    def debug(self):
        print("LED Green/Detected %s Yellow/Motion %s Red/Alarm %s do_detect %s repeat:%s" % (
            self.led_active.is_lit, self.led_motion.is_lit, self.led_alarm.is_lit, self.do_detect, self.repeat))

    #print("LED Yellow/Motion %s"  % ( led_motion.is_lit))
    #print("LED Red/Alarm %s"  % ( led_alarm.is_lit))
    #print("Button Green/Detection %s" % (btn_detection.is_pressed))
    #print("Button Blue/Debug %s"  % ( btn_debug.is_pressed))

    def pressed_btn_detection(self):
        print("BTN Detection pressed!")
        self.do_detect = not self.do_detect
        if self.do_detect:
            self.led_active.on()
            self.led_motion.off()
        else:
            self.led_active.off()
            self.led_motion.off()

    def draw_labels(self, frame, object_name, object_score, object_box):

        # Get bounding box coordinates and draw box
        # Interpreter can return coordinates that are outside of image dimensions, need to force them to be within image using max() and min()
        ymin = int(max(1, (object_box[0] * IMG_H)))
        xmin = int(max(1, (object_box[1] * IMG_W)))
        ymax = int(min(IMG_H, (object_box[2] * IMG_H)))
        xmax = int(min(IMG_W, (object_box[3] * IMG_W)))

        cv2.rectangle(frame, (xmin, ymin), (xmax, ymax), (10, 255, 0), 2)

        label = '%s: %d%%' % (object_name, object_score)  # Example: 'person: 72%'
        labelSize, baseLine = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)  # Get font size
        label_ymin = max(ymin, labelSize[1] + 10)  # Make sure not to draw label too close to top of window
        cv2.rectangle(frame, (xmin, label_ymin - labelSize[1] - 10), (xmin + labelSize[0], label_ymin + baseLine - 10),
                      (255, 255, 255), cv2.FILLED)  # Draw white box to put label text in
        cv2.putText(frame, label, (xmin, label_ymin - 7), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0),
                    2)  # Draw label text

    def run(self):
        try:
            self.run_main_loop()
            pass
        except KeyboardInterrupt:
            print("Interrupted by user. Cleaning up...")
            self.cleanup()
        except Exception as e:
            print(f"Unexpected error during run: {e}")
            self.cleanup()
            sys.exit(1)

    def cleanup(self):
        try:
            print("Cleaning up resources...")
            try:
                self.picam2.stop()
            except Exception as e:
                print(f"Error during camera stopping: {e}")
        except Exception as e:
            print(f"Error during cleanup: {e}")

    def send_message(self, message):
        url = f"https://api.telegram.org/bot{TELEGRAM_API_BOT}/sendMessage?chat_id={TELEGRAM_API_USER_ID}&text={message}"
        print(requests.get(url).json())  # this sends the message

    def run_main_loop(self):
        if self.do_detect:
            self.motion_sensor.wait_for_motion(10)
            self.has_motion = self.motion_sensor.motion_detected
            ts = time.time()
            timed = datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S')
            print("Motion detected: %s %s" % (self.has_motion, timed))
            if self.has_motion:
                self.led_motion.on()
            else:
                self.led_motion.off()

            if self.has_motion:
                print("Motion detected -> Start with Camera")

                self.picam2.start()

                experiments = 10
                has_bird = False
                has_person = False

                while experiments > 0:

                    frame1 = self.picam2.capture_array()
                    t1 = cv2.getTickCount()

                    # Acquire frame and resize to expected shape [1xHxWx3]
                    frame = frame1.copy()
                    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    frame_resized = cv2.resize(frame_rgb, (self.model_width, self.model_height))
                    input_data = np.expand_dims(frame_resized, axis=0)

                    # Normalize pixel values if using a floating model (i.e. if model is non-quantized)
                    if self.floating_model:
                        input_data = (np.float32(input_data) - self.model_input_mean) / self.model_input_std

                    # Perform the actual detection by running the model with the image as input
                    self.interpreter.set_tensor(self.model_input_details[0]['index'], input_data)
                    self.interpreter.invoke()

                    # Retrieve detection results
                    boxes = self.interpreter.get_tensor(self.model_output_details[self.model_boxes_idx]['index'])[
                        0]  # Bounding box coordinates of detected objects
                    classes = self.interpreter.get_tensor(self.model_output_details[self.model_classes_idx]['index'])[
                        0]  # Class index of detected objects
                    scores = self.interpreter.get_tensor(self.model_output_details[self.model_scores_idx]['index'])[
                        0]  # Confidence of detected objects

                    # Loop over all detections and draw detection box if confidence is above minimum threshold
                    for i in range(len(scores)):
                        if ((scores[i] > MIN_CONFIDENCE) and (scores[i] <= 1.0)):

                            # Draw label
                            object_name = self.labels[
                                int(classes[i])]  # Look up object name from "labels" array using class index
                            object_score = int(scores[i] * 100)
                            self.draw_labels(frame, object_name, object_score, boxes[i])

                            if object_name == "bird":
                                print("Bird found: %s" % object_score)
                                has_bird = True
                            if object_name == "person":
                                print("Person found: %s" % object_score)
                                has_person = True

                    # All the results have been drawn on the frame, so it's time to display it.
                    if with_ui:
                        cv2.imshow('Object detector', frame)

                    # Calculate framerate
                    t2 = cv2.getTickCount()
                    time1 = (t2 - t1) / self.freq
                    self.frame_rate_calc = 1 / time1

                    # Draw framerate in corner of frame
                    cv2.putText(frame, 'FPS: {0:.2f}'.format(self.frame_rate_calc), (30, 50), cv2.FONT_HERSHEY_SIMPLEX,
                                1, (255, 255, 0), 2, cv2.LINE_AA)

                    experiments = experiments - 1

                    # natural end of experiments or happy path: everything found fast. Dont use break.

                    if has_person or (has_bird and experiments > 5):
                        experiments = 0
                        self.save_frame_with_conditions(frame, has_bird, has_person)

                print("Finished with has_bird=%s has_person=%s after %d experiments" % (
                    has_bird, has_person, 10 - experiments))

                try:
                    self.picam2.stop()
                except Exception as e:
                    print(f"Error during camera stopping: {e}")
                if has_bird and not has_person:
                    self.has_alarm = True
                    self.has_solution = False
                    self.led_alarm.on()
                    self.buzz()
                    self.send_message("Pigeon detected!")
                else:
                    if self.has_alarm:
                        self.has_solution = True
                        self.send_message("Pigeon scared away!")
                    self.led_alarm.off()
                    self.has_alarm = False

                self._update_csv(timed, has_bird, has_person, self.has_alarm, self.has_solution)

        else:
            ts = time.time()
            timed = datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S')
            print("Waiting. %s" % timed)
            self.debug()
            sleep(1)

    def save_frame_with_conditions(self, frame, has_bird, has_person):
        """
		Save an OpenCV frame as a JPG file in DATA_DIR with a timestamped filename.
		Only saves if the total size of DATA_DIR is <= 2GB.

		Args:
			frame: OpenCV image (numpy array).
			DATA_DIR: Directory to save the image.
			motion_type: String, one of 'bird', 'nobird', or 'bird_person'.
		"""
        try:
            # Calculate total size of DATA_DIR
            total_size = 0
            for dirpath, dirnames, filenames in os.walk(DATA_DIR):
                for f in filenames:
                    fp = os.path.join(dirpath, f)
                    if os.path.isfile(fp):
                        total_size += os.path.getsize(fp)
            max_size = 2 * 1024 * 1024 * 1024  # 2GB

            if total_size > max_size:
                print("Directory exceeds 2GB, not saving image.")
                return False

            # Create timestamped filename
            ts = time.time()
            timestamp = datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d_%H%M%S')
            bird = "bird" if has_bird else "nobird"
            person = "person" if has_person else "noperson"
            filename = f"{timestamp}_motion_{bird}_{person}.jpg"
            filepath = os.path.join(DATA_DIR, filename)

            # Save the image
            cv2.imwrite(filepath, frame)
            print(f"Saved: {filepath}")
            return True
        except Exception as e:
            print(f"Error saving frame: {e}")
            return False

    def _update_csv(self, timestamp, has_bird, has_person, has_alarm, has_solution):
        """Append a detection record to the CSV file."""
        try:
            with open(self.csv_path, mode='a', newline='') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow([timestamp, int(has_bird), int(has_person), int(has_alarm), int(has_solution)])
        except Exception as e:
            print(f"Error writing to CSV: {e}")

    def buzz(self):
        self.buzzer.play("A5")
        sleep(1)
        self.buzzer.play("F4")
        sleep(1)
        self.buzzer.play("A5")
        sleep(1)
        self.buzzer.stop()


if __name__ == "__main__":
    try:
        print("Start app...")
        app = App()
        app.prepare_camera()
        app.prepare_tensorflow()

        while True:
            app.run_main_loop()


    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)
