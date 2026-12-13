# Copyright 2026 Lundquist, Pruchnik, de Graaf
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import rclpy
from rclpy.node import Node
from robot_info_msgs.msg import GameUserMsg
from std_msgs.msg import Int64
from std_msgs.msg import String


class InfoRos2Node(Node):

    def __init__(self):
        super().__init__('info_ros2_node')
        self.__sub_control = self.create_subscription(
            String,
            '/keyboard_control',
            self.control_callback,
            10
        )
        self.__sub_user_info = self.create_subscription(
            GameUserMsg,
            '/user_information',
            self.user_info_callback,
            10
        )
        self.__sub_result = self.create_subscription(
            Int64,
            '/result_information',
            self.result_callback,
            10
        )
        self.get_logger().info(
            'info_ros2_node started, listening to '
            '/keyboard_control, /user_information, /result_information...'
        )

    def control_callback(self, msg):
        self.get_logger().info(
            'Received /keyboard_control: {}'.format(msg.data)
        )

    def user_info_callback(self, msg):
        self.get_logger().info(
            'Received /user_information -> name: {}, username: {}, age: {}'.format(
                msg.name, msg.username, msg.age
            )
        )

    def result_callback(self, msg):
        self.get_logger().info(
            'Received /result_information -> score: {}'.format(msg.data)
        )


def main(args=None):
    rclpy.init(args=args)
    node = InfoRos2Node()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
