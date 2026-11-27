#!/usr/bin/python

# seven-segment module Main function
# Author: Eddy Ferre - ferree@seattleu.edu

from traceback import print_exc
from sys import stdout
from os import path
from re import compile, fullmatch
from time import monotonic, sleep
from argparse import ArgumentParser
from .display import *
from .clock import Clock


def main():
    clock = None
    channels_set = False
    clock_pattern = compile(r"([12]?)(\d):([0-5])(\d)")

    try:
        parser = ArgumentParser(description='Seven-Segment Clock Display')
        parser.add_argument('mode',
                            default='clock',
                            const='clock',
                            nargs='?',
                            choices=['clock', 'timer', 'stopwatch', 'freeform'],
                            help='list of modes (default: %(default)s)')
        parser.add_argument('-a',
                            '--alarm',
                            action='store',
                            help="Alarm time, H:MM format (24hr)")
        parser.add_argument('-m',
                            '--music',
                            action='store',
                            help="Music to play as alarm")
        parser.add_argument('-t',
                            '--timerstart',
                            action='store',
                            help="Timer start, MM:SS format")

        args = parser.parse_args()
        
                # Validate timer input before initializing the GPIO hardware.
        timer_seconds = None
        if args.mode == 'timer':
            if args.timerstart is None:
                raise ValueError("Timer mode requires --timerstart MM:SS")
            if fullmatch(r"([0-9]{1,2}):([0-5][0-9])", args.timerstart) is None:
                raise ValueError("Invalid --timerstart. Use MM:SS, with minutes 00-99 and seconds 00-59.")
            minutes, seconds = map(int, args.timerstart.split(":"))
            timer_seconds = minutes * 60 + seconds


        # Setup and Initialize the GPIO pins
        init_display(channels_set)

        if args.mode == 'clock':
            alarm = None
            music_file = None
            if args.alarm is not None:
                m = clock_pattern.match(args.alarm)
                if m is None:
                    print(f"ERROR: Invalid alarm argument '{args.alarm}'. Must be 'H:MM'")
                else:
                    print(f"Alarm set to {args.alarm}")
                    alarm = args.alarm.replace(":", "")
                    if m.group(1) == '':
                        alarm = " " + alarm
                    if args.music is not None:
                        if path.isfile(args.music):
                            music_file = args.music
                        else:
                            print(f"ERROR: Cannot find '{args.music}' file")

            print("Running 'clock' mode ...")
            clock = Clock()
            clock.set_alarm(alarm)
            clock.set_music(music_file)
            clock.start()
            # Stay in 'clock' mode until Ctrl+c
            while True:
                sleep(1.0)

        elif args.mode == 'stopwatch':
            # ADD YOUR CODE HERE (then remove 'pass')
            print("Running 'stopwatch' mode ...")
            # State 0: ready; State 1: running; State 2: stopped.
            state = 0
            start_time = None
            frozen_time = 0.0
            button_was_pressed = get_button_pressed()
            last_led_toggle = monotonic()
            led_state = False

            while True:
                now = monotonic()
                button_is_pressed = get_button_pressed()
                button_released = button_was_pressed and not button_is_pressed
                button_was_pressed = button_is_pressed

                if button_released:
                    if state == 0:
                        state = 1
                        start_time = monotonic()
                        last_led_toggle = start_time
                        led_state = False
                    elif state == 1:
                        frozen_time = monotonic() - start_time
                        state = 2
                        led_state = True
                    else:
                        state = 0
                        start_time = None
                        frozen_time = 0.0
                        led_state = False

                now = monotonic()
                if state == 1:
                    elapsed = now - start_time
                    # Toggle independently of display refresh; elapsed time always
                    # comes from monotonic(), not from counting loop iterations.
                    if now - last_led_toggle >= 0.5:
                        toggles = int((now - last_led_toggle) / 0.5)
                        if toggles % 2:
                            led_state = not led_state
                        last_led_toggle += toggles * 0.5
                elif state == 2:
                    elapsed = frozen_time
                else:
                    elapsed = 0.0

                tenths = int(elapsed * 10)
                tenths = min(tenths, 9999)  # Four digits: 999.9 seconds maximum.
                digits = f"{tenths // 10:03d}{tenths % 10}"
                activate_displays(digits, decimal_point=[False, False, True, False])
                set_led(led_state)
                sleep(0.005)

        elif args.mode == 'timer':
            # ADD YOUR CODE HERE (then remove 'pass')
            print(f"Running 'timer' mode from {args.timerstart} ...")
            deadline = monotonic() + timer_seconds
            button_was_pressed = get_button_pressed()
            last_colon_toggle = monotonic()
            colon_state = True
            alarm_led_state = False
            last_led_toggle = monotonic()

            while True:
                now = monotonic()
                remaining = max(0, int(deadline - now + 0.999999))

                if remaining > 0:
                    minutes, seconds = divmod(remaining, 60)
                    digits = f"{minutes:02d}{seconds:02d}"
                    if now - last_colon_toggle >= 0.5:
                        toggles = int((now - last_colon_toggle) / 0.5)
                        if toggles % 2:
                            colon_state = not colon_state
                        last_colon_toggle += toggles * 0.5
                    activate_displays(digits, set_colon=colon_state)
                    set_led(False)
                else:
                    # At zero, keep displaying 00:00 and blink the LED until
                    # the button is pressed.
                    activate_displays("0000", set_colon=True)
                    if now - last_led_toggle >= 0.5:
                        toggles = int((now - last_led_toggle) / 0.5)
                        if toggles % 2:
                            alarm_led_state = not alarm_led_state
                        last_led_toggle += toggles * 0.5
                    set_led(alarm_led_state)

                    if get_button_pressed():
                        set_led(False)
                        break

                sleep(0.005)

        else:   # args.mode == 'freeform'

            # Let user enter 4 characters
            string = input("Enter what you want the clock display to print: ")

            # Parse Clock entry
            m = clock_pattern.match(string)
            if m is None:
                pass
            elif m.group(1) == '2' and m.group(2) not in "0123":
                raise ValueError("Clock - Invalid entry")
            else:
                print("Valid clock entry")
                # Sets the Digits
                if m.group(1) == '':
                    digits = " "
                else:
                    digits = m.group(1)
                for i in range(2, 5):
                    digits += m.group(i)
                while True:
                    activate_displays(digits, set_colon=True)
            print("not a clock entry")

            # Parse number
            try:
                # noinspection PyUnusedLocal
                value = float(string)
                print("Valid number")
                # TODO: write your code here!
                # Watch for negative values, floating points...
            except ValueError:
                pass
                print("not a number")

            # Parse anything else
            valid_char = ''.join(list(SEGS_FOR_CHAR.keys())).replace("-", "\\-").replace("[","\[").replace("]","\]")
            print(valid_char)
            pattern = compile(
                rf"([{valid_char}])?(\.)?([{valid_char}])?(\.)?(:)?([{valid_char}])?(\.)?(')?([{valid_char}])?(\.)?")
            m = pattern.match(string)
            if m is None:
                pass
            elif m.groups() != (None, None, None, None, None, None, None, None, None, None):
                digit_group_indexes = [1, 3, 6, 9]
                dp_group_indexes = [2, 4, 7, 10]
                print(m.groups())
                digits = ""
                dp = [False] * 4
                for i in digit_group_indexes:
                    if m.group(i) is None:
                        digits += " "
                    else:
                        digits += m.group(i)
                dp_idx = 0
                for i in dp_group_indexes:
                    dp[dp_idx] = m.group(i) is not None
                    dp_idx += 1
                set_colon = m.group(5) is not None
                set_thousand = m.group(8) is not None
                while True:
                    activate_displays(digits, decimal_point=dp, set_colon=set_colon, set_thousand=set_thousand)

            digits = "-Err"
            print(f"Could not parse entry, showing: '{digits}'")
            while True:
                activate_displays(digits)

    except KeyboardInterrupt:
        if clock is not None:
            clock.stop()
        print("\b\b  \nCtrl+c pressed, exiting")
    except ValueError as e:
        print(e)
    except Exception:
        print("-" * 60)
        print_exc(file=stdout)
        print("-" * 60)
    finally:
        cleanup()


if __name__ == "__main__":
    main()
