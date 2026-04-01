// generated from rosidl_generator_c/resource/idl__struct.h.em
// with input from perception_msgs:msg/ArucoDetections.idl
// generated code does not contain a copyright notice

// IWYU pragma: private, include "perception_msgs/msg/aruco_detections.h"


#ifndef PERCEPTION_MSGS__MSG__DETAIL__ARUCO_DETECTIONS__STRUCT_H_
#define PERCEPTION_MSGS__MSG__DETAIL__ARUCO_DETECTIONS__STRUCT_H_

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
// Member 'detections'
#include "perception_msgs/msg/detail/aruco_detection__struct.h"

/// Struct defined in msg/ArucoDetections in the package perception_msgs.
typedef struct perception_msgs__msg__ArucoDetections
{
  std_msgs__msg__Header header;
  perception_msgs__msg__ArucoDetection__Sequence detections;
  uint32_t image_width;
  uint32_t image_height;
} perception_msgs__msg__ArucoDetections;

// Struct for a sequence of perception_msgs__msg__ArucoDetections.
typedef struct perception_msgs__msg__ArucoDetections__Sequence
{
  perception_msgs__msg__ArucoDetections * data;
  /// The number of valid items in data
  size_t size;
  /// The number of allocated items in data
  size_t capacity;
} perception_msgs__msg__ArucoDetections__Sequence;

#ifdef __cplusplus
}
#endif

#endif  // PERCEPTION_MSGS__MSG__DETAIL__ARUCO_DETECTIONS__STRUCT_H_
