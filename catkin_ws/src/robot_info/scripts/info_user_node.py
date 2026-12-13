#!/usr/bin/env python3
import rospy
from robotinfo_msgs.msg import GameUserMsg
from robotinfo_msgs.srv import SetGameDifficulty


class InfoUserNode(object):
    def __init__(self):
        rospy.init_node('info_user_node')

        self.__name = ''
        self.__username = ''
        self.__age = 0

        self.__pub_user_info = rospy.Publisher(
            '/user_information', GameUserMsg, queue_size=10, latch=True
        )

        self.__srv_client_difficulty = rospy.ServiceProxy(
            '/difficulty', SetGameDifficulty
        )

        rospy.loginfo('info_user_node started.')

    def request_user_data(self):
        while not rospy.is_shutdown():
            name = input('Enter player full name: ').strip()
            if name:
                self.__name = name
                break
            print('Full name cannot be empty. Please try again.')

        while not rospy.is_shutdown():
            username = input('Enter player username: ').strip()
            if username:
                self.__username = username
                break
            print('Username cannot be empty. Please try again.')

        while not rospy.is_shutdown():
            age_str = input('Enter player age: ').strip()
            try:
                age = int(age_str)
                if age > 0:
                    self.__age = age
                    break
                print('Age must be a positive integer.')
            except ValueError:
                print('Invalid input. Please enter a valid integer for age.')

    def publish_user_data(self):
        user_msg = GameUserMsg()
        user_msg.name = self.__name
        user_msg.username = self.__username
        user_msg.age = self.__age

        self.__pub_user_info.publish(user_msg)
        rospy.loginfo(
            'Published GameUserMsg -> name: {}, username: {}, age: {}'.format(
                user_msg.name, user_msg.username, user_msg.age
            )
        )

    def send_difficulty_request(self, difficulty):
        try:
            rospy.wait_for_service('/difficulty', timeout=5)
            response = self.__srv_client_difficulty(difficulty)
            return response.success
        except (rospy.ROSException, rospy.ServiceException) as e:
            rospy.logerr('Difficulty service call failed: {}'.format(e))
            return False

    def main(self):
        self.request_user_data()
        if rospy.is_shutdown():
            return

        self.publish_user_data()

        choice = input(
            'Set game difficulty (easy / medium / hard) or press Enter to keep default: '
        ).strip().lower()
        if choice in ('easy', 'medium', 'hard'):
            success = self.send_difficulty_request(choice)
            rospy.loginfo(
                'Difficulty service call result for "{}": success={}'.format(
                    choice, success
                )
            )
        elif choice:
            rospy.logwarn(
                'Invalid difficulty "{}". Allowed: easy, medium, hard.'.format(choice)
            )

        rospy.loginfo('info_user_node keeping latched /user_information active...')
        rospy.spin()


if __name__ == '__main__':
    try:
        info_node = InfoUserNode()
        info_node.main()
    except rospy.ROSInterruptException:
        pass