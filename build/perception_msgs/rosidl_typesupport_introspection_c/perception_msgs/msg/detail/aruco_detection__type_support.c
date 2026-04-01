// generated from rosidl_typesupport_introspection_c/resource/idl__type_support.c.em
// with input from perception_msgs:msg/ArucoDetection.idl
// generated code does not contain a copyright notice

#include <stddef.h>
#include "perception_msgs/msg/detail/aruco_detection__rosidl_typesupport_introspection_c.h"
#include "perception_msgs/msg/rosidl_typesupport_introspection_c__visibility_control.h"
#include "rosidl_typesupport_introspection_c/field_types.h"
#include "rosidl_typesupport_introspection_c/identifier.h"
#include "rosidl_typesupport_introspection_c/message_introspection.h"
#include "perception_msgs/msg/detail/aruco_detection__functions.h"
#include "perception_msgs/msg/detail/aruco_detection__struct.h"


// Include directives for member types
// Member `header`
#include "std_msgs/msg/header.h"
// Member `header`
#include "std_msgs/msg/detail/header__rosidl_typesupport_introspection_c.h"

#ifdef __cplusplus
extern "C"
{
#endif

void perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__ArucoDetection_init_function(
  void * message_memory, enum rosidl_runtime_c__message_initialization _init)
{
  // TODO(karsten1987): initializers are not yet implemented for typesupport c
  // see https://github.com/ros2/ros2/issues/397
  (void) _init;
  perception_msgs__msg__ArucoDetection__init(message_memory);
}

void perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__ArucoDetection_fini_function(void * message_memory)
{
  perception_msgs__msg__ArucoDetection__fini(message_memory);
}

size_t perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__size_function__ArucoDetection__corners(
  const void * untyped_member)
{
  (void)untyped_member;
  return 8;
}

const void * perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__get_const_function__ArucoDetection__corners(
  const void * untyped_member, size_t index)
{
  const float * member =
    (const float *)(untyped_member);
  return &member[index];
}

void * perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__get_function__ArucoDetection__corners(
  void * untyped_member, size_t index)
{
  float * member =
    (float *)(untyped_member);
  return &member[index];
}

void perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__fetch_function__ArucoDetection__corners(
  const void * untyped_member, size_t index, void * untyped_value)
{
  const float * item =
    ((const float *)
    perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__get_const_function__ArucoDetection__corners(untyped_member, index));
  float * value =
    (float *)(untyped_value);
  *value = *item;
}

void perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__assign_function__ArucoDetection__corners(
  void * untyped_member, size_t index, const void * untyped_value)
{
  float * item =
    ((float *)
    perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__get_function__ArucoDetection__corners(untyped_member, index));
  const float * value =
    (const float *)(untyped_value);
  *item = *value;
}

static rosidl_typesupport_introspection_c__MessageMember perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__ArucoDetection_message_member_array[8] = {
  {
    "header",  // name
    rosidl_typesupport_introspection_c__ROS_TYPE_MESSAGE,  // type
    0,  // upper bound of string
    NULL,  // members of sub message (initialized later)
    false,  // is key
    false,  // is array
    0,  // array size
    false,  // is upper bound
    offsetof(perception_msgs__msg__ArucoDetection, header),  // bytes offset in struct
    NULL,  // default value
    NULL,  // size() function pointer
    NULL,  // get_const(index) function pointer
    NULL,  // get(index) function pointer
    NULL,  // fetch(index, &value) function pointer
    NULL,  // assign(index, value) function pointer
    NULL  // resize(index) function pointer
  },
  {
    "id",  // name
    rosidl_typesupport_introspection_c__ROS_TYPE_INT32,  // type
    0,  // upper bound of string
    NULL,  // members of sub message
    false,  // is key
    false,  // is array
    0,  // array size
    false,  // is upper bound
    offsetof(perception_msgs__msg__ArucoDetection, id),  // bytes offset in struct
    NULL,  // default value
    NULL,  // size() function pointer
    NULL,  // get_const(index) function pointer
    NULL,  // get(index) function pointer
    NULL,  // fetch(index, &value) function pointer
    NULL,  // assign(index, value) function pointer
    NULL  // resize(index) function pointer
  },
  {
    "detect_ms",  // name
    rosidl_typesupport_introspection_c__ROS_TYPE_FLOAT,  // type
    0,  // upper bound of string
    NULL,  // members of sub message
    false,  // is key
    false,  // is array
    0,  // array size
    false,  // is upper bound
    offsetof(perception_msgs__msg__ArucoDetection, detect_ms),  // bytes offset in struct
    NULL,  // default value
    NULL,  // size() function pointer
    NULL,  // get_const(index) function pointer
    NULL,  // get(index) function pointer
    NULL,  // fetch(index, &value) function pointer
    NULL,  // assign(index, value) function pointer
    NULL  // resize(index) function pointer
  },
  {
    "callback_ms",  // name
    rosidl_typesupport_introspection_c__ROS_TYPE_FLOAT,  // type
    0,  // upper bound of string
    NULL,  // members of sub message
    false,  // is key
    false,  // is array
    0,  // array size
    false,  // is upper bound
    offsetof(perception_msgs__msg__ArucoDetection, callback_ms),  // bytes offset in struct
    NULL,  // default value
    NULL,  // size() function pointer
    NULL,  // get_const(index) function pointer
    NULL,  // get(index) function pointer
    NULL,  // fetch(index, &value) function pointer
    NULL,  // assign(index, value) function pointer
    NULL  // resize(index) function pointer
  },
  {
    "end_to_end_ms",  // name
    rosidl_typesupport_introspection_c__ROS_TYPE_FLOAT,  // type
    0,  // upper bound of string
    NULL,  // members of sub message
    false,  // is key
    false,  // is array
    0,  // array size
    false,  // is upper bound
    offsetof(perception_msgs__msg__ArucoDetection, end_to_end_ms),  // bytes offset in struct
    NULL,  // default value
    NULL,  // size() function pointer
    NULL,  // get_const(index) function pointer
    NULL,  // get(index) function pointer
    NULL,  // fetch(index, &value) function pointer
    NULL,  // assign(index, value) function pointer
    NULL  // resize(index) function pointer
  },
  {
    "center_x",  // name
    rosidl_typesupport_introspection_c__ROS_TYPE_FLOAT,  // type
    0,  // upper bound of string
    NULL,  // members of sub message
    false,  // is key
    false,  // is array
    0,  // array size
    false,  // is upper bound
    offsetof(perception_msgs__msg__ArucoDetection, center_x),  // bytes offset in struct
    NULL,  // default value
    NULL,  // size() function pointer
    NULL,  // get_const(index) function pointer
    NULL,  // get(index) function pointer
    NULL,  // fetch(index, &value) function pointer
    NULL,  // assign(index, value) function pointer
    NULL  // resize(index) function pointer
  },
  {
    "center_y",  // name
    rosidl_typesupport_introspection_c__ROS_TYPE_FLOAT,  // type
    0,  // upper bound of string
    NULL,  // members of sub message
    false,  // is key
    false,  // is array
    0,  // array size
    false,  // is upper bound
    offsetof(perception_msgs__msg__ArucoDetection, center_y),  // bytes offset in struct
    NULL,  // default value
    NULL,  // size() function pointer
    NULL,  // get_const(index) function pointer
    NULL,  // get(index) function pointer
    NULL,  // fetch(index, &value) function pointer
    NULL,  // assign(index, value) function pointer
    NULL  // resize(index) function pointer
  },
  {
    "corners",  // name
    rosidl_typesupport_introspection_c__ROS_TYPE_FLOAT,  // type
    0,  // upper bound of string
    NULL,  // members of sub message
    false,  // is key
    true,  // is array
    8,  // array size
    false,  // is upper bound
    offsetof(perception_msgs__msg__ArucoDetection, corners),  // bytes offset in struct
    NULL,  // default value
    perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__size_function__ArucoDetection__corners,  // size() function pointer
    perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__get_const_function__ArucoDetection__corners,  // get_const(index) function pointer
    perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__get_function__ArucoDetection__corners,  // get(index) function pointer
    perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__fetch_function__ArucoDetection__corners,  // fetch(index, &value) function pointer
    perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__assign_function__ArucoDetection__corners,  // assign(index, value) function pointer
    NULL  // resize(index) function pointer
  }
};

static const rosidl_typesupport_introspection_c__MessageMembers perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__ArucoDetection_message_members = {
  "perception_msgs__msg",  // message namespace
  "ArucoDetection",  // message name
  8,  // number of fields
  sizeof(perception_msgs__msg__ArucoDetection),
  false,  // has_any_key_member_
  perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__ArucoDetection_message_member_array,  // message members
  perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__ArucoDetection_init_function,  // function to initialize message memory (memory has to be allocated)
  perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__ArucoDetection_fini_function  // function to terminate message instance (will not free memory)
};

// this is not const since it must be initialized on first access
// since C does not allow non-integral compile-time constants
static rosidl_message_type_support_t perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__ArucoDetection_message_type_support_handle = {
  0,
  &perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__ArucoDetection_message_members,
  get_message_typesupport_handle_function,
  &perception_msgs__msg__ArucoDetection__get_type_hash,
  &perception_msgs__msg__ArucoDetection__get_type_description,
  &perception_msgs__msg__ArucoDetection__get_type_description_sources,
};

ROSIDL_TYPESUPPORT_INTROSPECTION_C_EXPORT_perception_msgs
const rosidl_message_type_support_t *
ROSIDL_TYPESUPPORT_INTERFACE__MESSAGE_SYMBOL_NAME(rosidl_typesupport_introspection_c, perception_msgs, msg, ArucoDetection)() {
  perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__ArucoDetection_message_member_array[0].members_ =
    ROSIDL_TYPESUPPORT_INTERFACE__MESSAGE_SYMBOL_NAME(rosidl_typesupport_introspection_c, std_msgs, msg, Header)();
  if (!perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__ArucoDetection_message_type_support_handle.typesupport_identifier) {
    perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__ArucoDetection_message_type_support_handle.typesupport_identifier =
      rosidl_typesupport_introspection_c__identifier;
  }
  return &perception_msgs__msg__ArucoDetection__rosidl_typesupport_introspection_c__ArucoDetection_message_type_support_handle;
}
#ifdef __cplusplus
}
#endif
