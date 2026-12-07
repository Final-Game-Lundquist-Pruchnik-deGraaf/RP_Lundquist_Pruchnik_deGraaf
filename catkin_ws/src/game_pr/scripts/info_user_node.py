#request full name, username and age through terminal
#validate and store info inside node's class
 #--> no global variables
#publish info for both game_node and result_game_node through /user_infomation topic using custom message GameUserMs
# --> definition custom message:
#        string name
#        string usernmae
#        int64 age

import rospy
#from std_msgs.msg import String
from game_msgs.msg import GameUserMsg

class UserInfoNode(object):
    def __init__(self):
        rospy.init_node('info_user_node')

        self.__pub_UserInfo = rospy.Publisher('/user_information', GameUserMsg, queue_size = 10)

        # #only publish once, so no need to declare rate
        # self.__rate = rospy.Rate(10)

    def main(self):

        userinfo_msg = GameUserMsg()
        userinfo_msg.full_name = input("Enter full name: ")
        userinfo_msg.user_name = input("Enter username: ")
        userinfo_msg.age = int(input("Enter age: "))
        self.__pub_UserInfo.publish(userinfo_msg)


        rospy.loginfo("Published GameUserMsg message: Full_name: {}, username: {}, age: {}".format(userinfo_msg.full_name, userinfo_msg.user_name, userinfo_msg.age))

        # while not rospy.is_shutdown():
        #     self.__rate.sleep()

if __name__ == '__main__':
        user_info = UserInfoNode()
        user_info.main()
    
