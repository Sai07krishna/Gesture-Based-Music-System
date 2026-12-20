import cv2
import mediapipe as mp
import pygame
import os
import time


# Initialize MediaPipe hands and drawing utils
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1)
mp_draw = mp.solutions.drawing_utils

# Initialize Pygame for music playback
pygame.mixer.init()

# Load music files
music_files = [file for file in os.listdir() if file.endswith('.mp3')]
if not music_files:
    print("No music files found!")
else:
    print(f"Music files found: {music_files}")

current_song_index = 0
is_playing = False
is_paused = False  # Track if music is paused
thumbs_up = False  # Track if thumbs up was shown
last_swipe_time = time.time()  # Last time a swipe was detected
swipe_cooldown = 1  # Cooldown period in seconds for swiping

# Function to play music
def play_music(index):
    global is_playing, is_paused
    try:
        print(f"Attempting to play song: {music_files[index]}")
        pygame.mixer.music.load(music_files[index])
        pygame.mixer.music.play()
        is_playing = True
        is_paused = False
        print(f"Playing {music_files[index]} successfully.")
    except pygame.error as e:
        print(f"Error loading or playing the song: {e}")

# Function to pause music
def pause_music():
    global is_paused, is_playing
    if is_playing and not is_paused:
        print("Pausing music")
        pygame.mixer.music.pause()
        is_paused = True

# Function to resume music
def resume_music():
    global is_paused, is_playing
    if is_paused:
        print("Resuming music")
        pygame.mixer.music.unpause()
        is_paused = False

# Function to skip to the next song
def skip_song():
    global current_song_index
    if len(music_files) > 0:
        current_song_index = (current_song_index + 1) % len(music_files)
        play_music(current_song_index)
    else:
        print("No more songs to skip to.")

# Function to go to the previous song
def previous_song():
    global current_song_index
    if len(music_files) > 0:
        current_song_index = (current_song_index - 1) % len(music_files)
        play_music(current_song_index)
    else:
        print("No more songs to go back to.")

# Function to change volume based on hand gesture
def change_volume(volume_level):
    pygame.mixer.music.set_volume(volume_level)

# Start webcam capture
cam = cv2.VideoCapture(0)

while True:
    success, frame = cam.read()
    if not success:
        break

    frame = cv2.flip(frame, 1)  # Mirror the image
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    # Detect hands
    result = hands.process(rgb_frame)
    if result.multi_hand_landmarks:
        for hand_landmarks in result.multi_hand_landmarks:
            mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            landmarks = hand_landmarks.landmark

            # Get key landmarks: thumb tip (id: 4), wrist (id: 0)
            thumb_tip = landmarks[4]
            wrist = landmarks[0]

            # Detect thumbs up (thumb tip above wrist)
            if thumb_tip.y < wrist.y:  # Thumbs up
                if not thumbs_up:  # If previously it was not thumbs up
                    print("Thumbs Up Detected")
                    if not is_playing:  # If nothing is playing, play music
                        play_music(current_song_index)
                    elif is_paused:  # If paused, resume the music
                        resume_music()
                    thumbs_up = True  # Set the state to thumbs up

            # Detect thumbs down (thumb tip below wrist)
            elif thumb_tip.y > wrist.y:  # Thumbs down
                if thumbs_up:  # If previously it was thumbs up
                    print("Thumbs Down Detected")
                    pause_music()
                    thumbs_up = False  # Set the state to thumbs down

            # Gesture: Swipe right to skip song (detecting a right swipe movement)
            index_finger_tip = landmarks[8]
            if index_finger_tip.x > 0.7:  # Gesture to right
                current_time = time.time()
                if current_time - last_swipe_time > swipe_cooldown:  # Check cooldown
                    skip_song()
                    last_swipe_time = current_time  # Update last swipe time

            # Gesture: Swipe left to go back to the previous song
            elif index_finger_tip.x < 0.3:  # Gesture to left
                current_time = time.time()
                if current_time - last_swipe_time > swipe_cooldown:  # Check cooldown
                    previous_song()
                    last_swipe_time = current_time  # Update last swipe time

            # Gesture: Volume control (based on hand height)
            middle_finger_tip = landmarks[12]
            volume_level = 1 - middle_finger_tip.y  # Use y position to adjust volume
            change_volume(volume_level)

    # Show the webcam feed with landmarks drawn
    cv2.imshow("Gesture-Controlled Music Player", frame)

    # Press 'q' to quit
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Release resources
cam.release()
cv2.destroyAllWindows()
pygame.mixer.music.stop()