;; Auto-generated. Do not edit!


(when (boundp 'game_msgs::GameUserMsg)
  (if (not (find-package "GAME_MSGS"))
    (make-package "GAME_MSGS"))
  (shadow 'GameUserMsg (find-package "GAME_MSGS")))
(unless (find-package "GAME_MSGS::GAMEUSERMSG")
  (make-package "GAME_MSGS::GAMEUSERMSG"))

(in-package "ROS")
;;//! \htmlinclude GameUserMsg.msg.html


(defclass game_msgs::GameUserMsg
  :super ros::object
  :slots (_full_name _user_name _age ))

(defmethod game_msgs::GameUserMsg
  (:init
   (&key
    ((:full_name __full_name) "")
    ((:user_name __user_name) "")
    ((:age __age) 0)
    )
   (send-super :init)
   (setq _full_name (string __full_name))
   (setq _user_name (string __user_name))
   (setq _age (round __age))
   self)
  (:full_name
   (&optional __full_name)
   (if __full_name (setq _full_name __full_name)) _full_name)
  (:user_name
   (&optional __user_name)
   (if __user_name (setq _user_name __user_name)) _user_name)
  (:age
   (&optional __age)
   (if __age (setq _age __age)) _age)
  (:serialization-length
   ()
   (+
    ;; string _full_name
    4 (length _full_name)
    ;; string _user_name
    4 (length _user_name)
    ;; int64 _age
    8
    ))
  (:serialize
   (&optional strm)
   (let ((s (if strm strm
              (make-string-output-stream (send self :serialization-length)))))
     ;; string _full_name
       (write-long (length _full_name) s) (princ _full_name s)
     ;; string _user_name
       (write-long (length _user_name) s) (princ _user_name s)
     ;; int64 _age
#+(or :alpha :irix6 :x86_64)
       (progn (sys::poke _age (send s :buffer) (send s :count) :long) (incf (stream-count s) 8))
#-(or :alpha :irix6 :x86_64)
       (cond ((and (class _age) (= (length (_age . bv)) 2)) ;; bignum
              (write-long (ash (elt (_age . bv) 0) 0) s)
              (write-long (ash (elt (_age . bv) 1) -1) s))
             ((and (class _age) (= (length (_age . bv)) 1)) ;; big1
              (write-long (elt (_age . bv) 0) s)
              (write-long (if (>= _age 0) 0 #xffffffff) s))
             (t                                         ;; integer
              (write-long _age s)(write-long (if (>= _age 0) 0 #xffffffff) s)))
     ;;
     (if (null strm) (get-output-stream-string s))))
  (:deserialize
   (buf &optional (ptr- 0))
   ;; string _full_name
     (let (n) (setq n (sys::peek buf ptr- :integer)) (incf ptr- 4) (setq _full_name (subseq buf ptr- (+ ptr- n))) (incf ptr- n))
   ;; string _user_name
     (let (n) (setq n (sys::peek buf ptr- :integer)) (incf ptr- 4) (setq _user_name (subseq buf ptr- (+ ptr- n))) (incf ptr- n))
   ;; int64 _age
#+(or :alpha :irix6 :x86_64)
      (setf _age (prog1 (sys::peek buf ptr- :long) (incf ptr- 8)))
#-(or :alpha :irix6 :x86_64)
      (setf _age (let ((b0 (prog1 (sys::peek buf ptr- :integer) (incf ptr- 4)))
                  (b1 (prog1 (sys::peek buf ptr- :integer) (incf ptr- 4))))
              (cond ((= b1 -1) b0)
                     ((and (= b1  0)
                           (<= lisp::most-negative-fixnum b0 lisp::most-positive-fixnum))
                      b0)
                    ((= b1  0) (make-instance bignum :size 1 :bv (integer-vector b0)))
                    (t (make-instance bignum :size 2 :bv (integer-vector b0 (ash b1 1)))))))
   ;;
   self)
  )

(setf (get game_msgs::GameUserMsg :md5sum-) "86666d17b19b375cde482458f4b657fe")
(setf (get game_msgs::GameUserMsg :datatype-) "game_msgs/GameUserMsg")
(setf (get game_msgs::GameUserMsg :definition-)
      "string full_name
string user_name
int64 age
")



(provide :game_msgs/GameUserMsg "86666d17b19b375cde482458f4b657fe")


