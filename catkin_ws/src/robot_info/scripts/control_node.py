#!/usr/bin/env python3
import os
import select
import sys
import termios
import tty
import rospy
from std_msgs.msg import String


class ControlNode(object):
    def __init__(self):
        rospy.init_node('control_node')

        # Publisher for keyboard movement/action commands
        self.__pub_control = rospy.Publisher(
            '/keyboard_control', String, queue_size=10
        )
        self.__rate = rospy.Rate(30)

        rospy.loginfo('control_node started.')

    def get_key(self, fd, timeout=0.05):
        ready, _, _ = select.select([fd], [], [], timeout)
        if not ready:
            return None

        data = os.read(fd, 3)
        return data.decode('utf-8', errors='ignore')

    def map_key_to_command(self, key):
        key_map = {
            'w': 'UP',
            'W': 'UP',
            's': 'DOWN',
            'S': 'DOWN',
            'd': 'RIGHT',
            'D': 'RIGHT',
            'a': 'LEFT',
            'A': 'LEFT',
            '\x1b[A': 'UP',
            '\x1b[B': 'DOWN',
            '\x1b[C': 'RIGHT',
            '\x1b[D': 'LEFT',
            '\x1bOA': 'UP',
            '\x1bOB': 'DOWN',
            '\x1bOC': 'RIGHT',
            '\x1bOD': 'LEFT',
            ' ': 'SHOT',
            '\r': 'START',
            '\n': 'START',
        }
        return key_map.get(key)

    def main(self):
        print('=== CONTROL NODE ===')
        print('W / A / S / D (or Arrows) : UP / LEFT / DOWN / RIGHT')
        print('Spacebar                  : SHOT')
        print('Enter                     : START / RESTART')
        print('q / Ctrl+C                : Quit control_node')

        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setcbreak(fd)
            while not rospy.is_shutdown():
                key = self.get_key(fd)
                if key is None:
                    self.__rate.sleep()
                    continue

                if key in ('q', 'Q', '\x03'):
                    rospy.loginfo('Quit key pressed. Shutting down control_node.')
                    break

                command = self.map_key_to_command(key)
                if command is not None:
                    msg = String()
                    msg.data = command
                    self.__pub_control.publish(msg)
                    rospy.loginfo('Published command: {}'.format(command))
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)


if __name__ == '__main__':
    try:
        control_node = ControlNode()
        control_node.main()
    except rospy.ROSInterruptException:
        pass
