// generated from rosidl_typesupport_introspection_c/resource/idl__type_support.c.em
// with input from perception_msgs:msg/ArucoDetections.idl
// generated code does not contain a copyright notice

#include <stddef.h>
#include "perception_msgs/msg/detail/aruco_detections__rosidl_typesupport_introspection_c.h"
#include "perception_msgs/msg/rosidl_typesupport_introspection_c__visibility_control.h"
#include "rosidl_typesupport_introspection_c/field_types.h"
#include "rosidl_typesupport_introspection_c/identifier.h"
#include "rosidl_typesupport_introspection_c/message_introspection.h"
#include "perception_msgs/msg/detail/aruco_detections__functions.h"
#include "perception_msgs/msg/detail/aruco_detections__struct.h"


// Include directives for member types
// Member `header`
#include "std_msgs/msg/header.h"
// Member `header`
#include "std_msgs/msg/detail/header__rosidl_typesupport_introspection_c.h"
// Member `detections`
#include "perception_msgs/msg/aruco_detection.h"
// Member `detections`
#include "perception_msgs/msg/detail/aruco_detection__rosidl_typesupport_introspection_c.h"

#ifdef __cplusplus
extern "C"
{
#endif

void perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__ArucoDetections_init_function(
  void * message_memory, enum rosidl_runtime_c__message_initialization _init)
{
  // TODO(karsten1987): initializers are not yet implemented for typesupport c
  // see https://github.com/ros2/ros2/issues/397
  (void) _init;
  perception_msgs__msg__ArucoDetections__init(message_memory);
}

void perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__ArucoDetections_fini_function(void * message_memory)
{
  perception_msgs__msg__ArucoDetections__fini(message_memory);
}

size_t perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__size_function__ArucoDetections__detections(
  const void * untyped_member)
{
  const perception_msgs__msg__ArucoDetection__Sequence * member =
    (const perception_msgs__msg__ArucoDetection__Sequence *)(untyped_member);
  return member->size;
}

const void * perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__get_const_function__ArucoDetections__detections(
  const void * untyped_member, size_t index)
{
  const perception_msgs__msg__ArucoDetection__Sequence * member =
    (const perception_msgs__msg__ArucoDetection__Sequence *)(untyped_member);
  return &member->data[index];
}

void * perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__get_function__ArucoDetections__detections(
  void * untyped_member, size_t index)
{
  perception_msgs__msg__ArucoDetection__Sequence * member =
    (perception_msgs__msg__ArucoDetection__Sequence *)(untyped_member);
  return &member->data[index];
}

void perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__fetch_function__ArucoDetections__detections(
  const void * untyped_member, size_t index, void * untyped_value)
{
  const perception_msgs__msg__ArucoDetection * item =
    ((const perception_msgs__msg__ArucoDetection *)
    perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__get_const_function__ArucoDetections__detections(untyped_member, index));
  perception_msgs__msg__ArucoDetection * value =
    (perception_msgs__msg__ArucoDetection *)(untyped_value);
  *value = *item;
}

void perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__assign_function__ArucoDetections__detections(
  void * untyped_member, size_t index, const void * untyped_value)
{
  perception_msgs__msg__ArucoDetection * item =
    ((perception_msgs__msg__ArucoDetection *)
    perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__get_function__ArucoDetections__detections(untyped_member, index));
  const perception_msgs__msg__ArucoDetection * value =
    (const perception_msgs__msg__ArucoDetection *)(untyped_value);
  *item = *value;
}

bool perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__resize_function__ArucoDetections__detections(
  void * untyped_member, size_t size)
{
  perception_msgs__msg__ArucoDetection__Sequence * member =
    (perception_msgs__msg__ArucoDetection__Sequence *)(untyped_member);
  perception_msgs__msg__ArucoDetection__Sequence__fini(member);
  return perception_msgs__msg__ArucoDetection__Sequence__init(member, size);
}

static rosidl_typesupport_introspection_c__MessageMember perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__ArucoDetections_message_member_array[4] = {
  {
    "header",  // name
    rosidl_typesupport_introspection_c__ROS_TYPE_MESSAGE,  // type
    0,  // upper bound of string
    NULL,  // members of sub message (initialized later)
    false,  // is key
    false,  // is array
    0,  // array size
    false,  // is upper bound
    offsetof(perception_msgs__msg__ArucoDetections, header),  // bytes offset in struct
    NULL,  // default value
    NULL,  // size() function pointer
    NULL,  // get_const(index) function pointer
    NULL,  // get(index) function pointer
    NULL,  // fetch(index, &value) function pointer
    NULL,  // assign(index, value) function pointer
    NULL  // resize(index) function pointer
  },
  {
    "detections",  // name
    rosidl_typesupport_introspection_c__ROS_TYPE_MESSAGE,  // type
    0,  // upper bound of string
    NULL,  // members of sub message (initialized later)
    false,  // is key
    true,  // is array
    0,  // array size
    false,  // is upper bound
    offsetof(perception_msgs__msg__ArucoDetections, detections),  // bytes offset in struct
    NULL,  // default value
    perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__size_function__ArucoDetections__detections,  // size() function pointer
    perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__get_const_function__ArucoDetections__detections,  // get_const(index) function pointer
    perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__get_function__ArucoDetections__detections,  // get(index) function pointer
    perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__fetch_function__ArucoDetections__detections,  // fetch(index, &value) function pointer
    perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__assign_function__ArucoDetections__detections,  // assign(index, value) function pointer
    perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__resize_function__ArucoDetections__detections  // resize(index) function pointer
  },
  {
    "image_width",  // name
    rosidl_typesupport_introspection_c__ROS_TYPE_UINT32,  // type
    0,  // upper bound of string
    NULL,  // members of sub message
    false,  // is key
    false,  // is array
    0,  // array size
    false,  // is upper bound
    offsetof(perception_msgs__msg__ArucoDetections, image_width),  // bytes offset in struct
    NULL,  // default value
    NULL,  // size() function pointer
    NULL,  // get_const(index) function pointer
    NULL,  // get(index) function pointer
    NULL,  // fetch(index, &value) function pointer
    NULL,  // assign(index, value) function pointer
    NULL  // resize(index) function pointer
  },
  {
    "image_height",  // name
    rosidl_typesupport_introspection_c__ROS_TYPE_UINT32,  // type
    0,  // upper bound of string
    NULL,  // members of sub message
    false,  // is key
    false,  // is array
    0,  // array size
    false,  // is upper bound
    offsetof(perception_msgs__msg__ArucoDetections, image_height),  // bytes offset in struct
    NULL,  // default value
    NULL,  // size() function pointer
    NULL,  // get_const(index) function pointer
    NULL,  // get(index) function pointer
    NULL,  // fetch(index, &value) function pointer
    NULL,  // assign(index, value) function pointer
    NULL  // resize(index) function pointer
  }
};

static const rosidl_typesupport_introspection_c__MessageMembers perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__ArucoDetections_message_members = {
  "perception_msgs__msg",  // message namespace
  "ArucoDetections",  // message name
  4,  // number of fields
  sizeof(perception_msgs__msg__ArucoDetections),
  false,  // has_any_key_member_
  perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__ArucoDetections_message_member_array,  // message members
  perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__ArucoDetections_init_function,  // function to initialize message memory (memory has to be allocated)
  perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__ArucoDetections_fini_function  // function to terminate message instance (will not free memory)
};

// this is not const since it must be initialized on first access
// since C does not allow non-integral compile-time constants
static rosidl_message_type_support_t perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__ArucoDetections_message_type_support_handle = {
  0,
  &perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__ArucoDetections_message_members,
  get_message_typesupport_handle_function,
  &perception_msgs__msg__ArucoDetections__get_type_hash,
  &perception_msgs__msg__ArucoDetections__get_type_description,
  &perception_msgs__msg__ArucoDetections__get_type_description_sources,
};

ROSIDL_TYPESUPPORT_INTROSPECTION_C_EXPORT_perception_msgs
const rosidl_message_type_support_t *
ROSIDL_TYPESUPPORT_INTERFACE__MESSAGE_SYMBOL_NAME(rosidl_typesupport_introspection_c, perception_msgs, msg, ArucoDetections)() {
  perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__ArucoDetections_message_member_array[0].members_ =
    ROSIDL_TYPESUPPORT_INTERFACE__MESSAGE_SYMBOL_NAME(rosidl_typesupport_introspection_c, std_msgs, msg, Header)();
  perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__ArucoDetections_message_member_array[1].members_ =
    ROSIDL_TYPESUPPORT_INTERFACE__MESSAGE_SYMBOL_NAME(rosidl_typesupport_introspection_c, perception_msgs, msg, ArucoDetection)();
  if (!perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__ArucoDetections_message_type_support_handle.typesupport_identifier) {
    perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__ArucoDetections_message_type_support_handle.typesupport_identifier =
      rosidl_typesupport_introspection_c__identifier;
  }
  return &perception_msgs__msg__ArucoDetections__rosidl_typesupport_introspection_c__ArucoDetections_message_type_support_handle;
}
#ifdef __cplusplus
}
#endif
