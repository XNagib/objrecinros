// generated from rosidl_generator_c/resource/idl__struct.h.em
// with input from perception_msgs:msg/ArucoDetection.idl
// generated code does not contain a copyright notice

// IWYU pragma: private, include "perception_msgs/msg/aruco_detection.h"


#ifndef PERCEPTION_MSGS__MSG__DETAIL__ARUCO_DETECTION__STRUCT_H_
#define PERCEPTION_MSGS__MSG__DETAIL__ARUCO_DETECTION__STRUCT_H_

#ifdef __cplusplus
extern "C"
{
#endif

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

// Constants defined in the message

// Include directives for member types
// Member 'header'
#include "std_msgs/msg/detail/header__struct.h"

/// Struct defined in msg/ArucoDetection in the package perception_msgs.
typedef struct perception_msgs__msg__ArucoDetection
{
  std_msgs__msg__Header header;
  int32_t id;
  float detect_ms;
  float callback_ms;
  float end_to_end_ms;
  float center_x;
  float center_y;
  float corners[8];
} perception_msgs__msg__ArucoDetection;

// Struct for a sequence of perception_msgs__msg__ArucoDetection.
typedef struct perception_msgs__msg__ArucoDetection__Sequence
{
  perception_msgs__msg__ArucoDetection * data;
  /// The number of valid items in data
  size_t size;
  /// The number of allocated items in data
  size_t capacity;
} perception_msgs__msg__ArucoDetection__Sequence;

#ifdef __cplusplus
}
#endif

#endif  // PERCEPTION_MSGS__MSG__DETAIL__ARUCO_DETECTION__STRUCT_H_
