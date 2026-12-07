// Auto-generated. Do not edit!

// (in-package game_msgs.msg)


"use strict";

const _serializer = _ros_msg_utils.Serialize;
const _arraySerializer = _serializer.Array;
const _deserializer = _ros_msg_utils.Deserialize;
const _arrayDeserializer = _deserializer.Array;
const _finder = _ros_msg_utils.Find;
const _getByteLength = _ros_msg_utils.getByteLength;

//-----------------------------------------------------------

class GameUserMsg {
  constructor(initObj={}) {
    if (initObj === null) {
      // initObj === null is a special case for deserialization where we don't initialize fields
      this.full_name = null;
      this.user_name = null;
      this.age = null;
    }
    else {
      if (initObj.hasOwnProperty('full_name')) {
        this.full_name = initObj.full_name
      }
      else {
        this.full_name = '';
      }
      if (initObj.hasOwnProperty('user_name')) {
        this.user_name = initObj.user_name
      }
      else {
        this.user_name = '';
      }
      if (initObj.hasOwnProperty('age')) {
        this.age = initObj.age
      }
      else {
        this.age = 0;
      }
    }
  }

  static serialize(obj, buffer, bufferOffset) {
    // Serializes a message object of type GameUserMsg
    // Serialize message field [full_name]
    bufferOffset = _serializer.string(obj.full_name, buffer, bufferOffset);
    // Serialize message field [user_name]
    bufferOffset = _serializer.string(obj.user_name, buffer, bufferOffset);
    // Serialize message field [age]
    bufferOffset = _serializer.int64(obj.age, buffer, bufferOffset);
    return bufferOffset;
  }

  static deserialize(buffer, bufferOffset=[0]) {
    //deserializes a message object of type GameUserMsg
    let len;
    let data = new GameUserMsg(null);
    // Deserialize message field [full_name]
    data.full_name = _deserializer.string(buffer, bufferOffset);
    // Deserialize message field [user_name]
    data.user_name = _deserializer.string(buffer, bufferOffset);
    // Deserialize message field [age]
    data.age = _deserializer.int64(buffer, bufferOffset);
    return data;
  }

  static getMessageSize(object) {
    let length = 0;
    length += _getByteLength(object.full_name);
    length += _getByteLength(object.user_name);
    return length + 16;
  }

  static datatype() {
    // Returns string type for a message object
    return 'game_msgs/GameUserMsg';
  }

  static md5sum() {
    //Returns md5sum for a message object
    return '86666d17b19b375cde482458f4b657fe';
  }

  static messageDefinition() {
    // Returns full string definition for message
    return `
    string full_name
    string user_name
    int64 age
    `;
  }

  static Resolve(msg) {
    // deep-construct a valid message object instance of whatever was passed in
    if (typeof msg !== 'object' || msg === null) {
      msg = {};
    }
    const resolved = new GameUserMsg(null);
    if (msg.full_name !== undefined) {
      resolved.full_name = msg.full_name;
    }
    else {
      resolved.full_name = ''
    }

    if (msg.user_name !== undefined) {
      resolved.user_name = msg.user_name;
    }
    else {
      resolved.user_name = ''
    }

    if (msg.age !== undefined) {
      resolved.age = msg.age;
    }
    else {
      resolved.age = 0
    }

    return resolved;
    }
};

module.exports = GameUserMsg;
