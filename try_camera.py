from picamzero import Camera
import os

home_dir = os.environ['HOME']

print("HOME : %s" % (home_dir)) 
cam = Camera()

# cam.start_preview()
cam.capture_sequence(f"{home_dir}/Desktop/sequence.jpg", num_images=3, interval=2)
#sleep(5)
#cam.stop_preview()