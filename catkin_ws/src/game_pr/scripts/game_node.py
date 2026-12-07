#game logic node, devided into three seperate phases:
#  phase 1: Welcome 
#  -- receive player info published by info_user_node, store inside class
#  -- display welcome message with player's name
#  phase 2: Game
# -- run game, updating pplayer object according to commands received from control_node
#   ----> control node published RIGHT, LEFT, UP, DOWN 
# -- user must be able to move up, down, left, right using arrow keys
#  phase 3: Final
# -- detect end of game, calculate final score and publish that value to result_game_node through /result_information using std_msgs/Int64




