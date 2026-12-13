#!/usr/bin/env python3
import rospy
from std_msgs.msg import Int64
from robotinfo_msgs.msg import GameUserMsg
from robotinfo_msgs.srv import GetUserScore


class ResultGameNode(object):
    def __init__(self):
        rospy.init_node('result_game_node')

        self.__name = ''
        self.__username = ''
        self.__age = 0
        self.__final_score = 0
        self.__has_user_info = False
        self.__result_received = False

        # Subscribers for player info and final game score
        self.__sub_user_info = rospy.Subscriber(
            '/user_information', GameUserMsg, self.user_info_callback, queue_size=10
        )
        self.__sub_result_info = rospy.Subscriber(
            '/result_information', Int64, self.result_info_callback, queue_size=10
        )

        self.__srv_client_user_score = rospy.ServiceProxy(
            '/user_score', GetUserScore
        )

        self.__rate = rospy.Rate(10)
        rospy.loginfo('result_game_node started and waiting for game results...')

    def user_info_callback(self, msg):
        self.__name = msg.name
        self.__username = msg.username
        self.__age = msg.age
        self.__has_user_info = True
        rospy.loginfo(
            'Received player info -> name: {}, username: {}, age: {}'.format(
                self.__name, self.__username, self.__age
            )
        )

    def result_info_callback(self, msg):
        self.__final_score = msg.data
        self.__result_received = True
        rospy.loginfo('Received final score: {}'.format(self.__final_score))

    def send_user_score_request(self, username):
        try:
            rospy.wait_for_service('/user_score', timeout=5)
            response = self.__srv_client_user_score(username)
            return response.score
        except (rospy.ROSException, rospy.ServiceException) as e:
            rospy.logerr('Service call /user_score failed: {}'.format(e))
            return None

    def main(self):
        while not rospy.is_shutdown():
            if self.__result_received:
                self.__result_received = False
                username = self.__username if self.__has_user_info else 'unknown'

                print('\n================ GAME RESULT ================')
                print('Player Username : {}'.format(username))
                print('Final Score     : {}'.format(self.__final_score))

                percentage = self.send_user_score_request(username)
                if percentage is not None:
                    print('Score Percentage: {}%'.format(percentage))
                    rospy.loginfo(
                        'Final result for {}: score={}, percentage={}%'.format(
                            username, self.__final_score, percentage
                        )
                    )
                else:
                    print('Score Percentage: unavailable (/user_score call failed)')
                print('=============================================\n')

            self.__rate.sleep()


if __name__ == '__main__':
    try:
        result_node = ResultGameNode()
        result_node.main()
    except rospy.ROSInterruptException:
        pass