// generated from rosidl_generator_cpp/resource/idl__builder.hpp.em
// with input from perception_msgs:msg/ArucoDetections.idl
// generated code does not contain a copyright notice

// IWYU pragma: private, include "perception_msgs/msg/aruco_detections.hpp"


#ifndef PERCEPTION_MSGS__MSG__DETAIL__ARUCO_DETECTIONS__BUILDER_HPP_
#define PERCEPTION_MSGS__MSG__DETAIL__ARUCO_DETECTIONS__BUILDER_HPP_

#include <algorithm>
#include <utility>

#include "perception_msgs/msg/detail/aruco_detections__struct.hpp"
#include "rosidl_runtime_cpp/message_initialization.hpp"


namespace perception_msgs
{

namespace msg
{

namespace builder
{

class Init_ArucoDetections_image_height
{
public:
  explicit Init_ArucoDetections_image_height(::perception_msgs::msg::ArucoDetections & msg)
  : msg_(msg)
  {}
  ::perception_msgs::msg::ArucoDetections image_height(::perception_msgs::msg::ArucoDetections::_image_height_type arg)
  {
    msg_.image_height = std::move(arg);
    return std::move(msg_);
  }

private:
  ::perception_msgs::msg::ArucoDetections msg_;
};

class Init_ArucoDetections_image_width
{
public:
  explicit Init_ArucoDetections_image_width(::perception_msgs::msg::ArucoDetections & msg)
  : msg_(msg)
  {}
  Init_ArucoDetections_image_height image_width(::perception_msgs::msg::ArucoDetections::_image_width_type arg)
  {
    msg_.image_width = std::move(arg);
    return Init_ArucoDetections_image_height(msg_);
  }

private:
  ::perception_msgs::msg::ArucoDetections msg_;
};

class Init_ArucoDetections_detections
{
public:
  explicit Init_ArucoDetections_detections(::perception_msgs::msg::ArucoDetections & msg)
  : msg_(msg)
  {}
  Init_ArucoDetections_image_width detections(::perception_msgs::msg::ArucoDetections::_detections_type arg)
  {
    msg_.detections = std::move(arg);
    return Init_ArucoDetections_image_width(msg_);
  }

private:
  ::perception_msgs::msg::ArucoDetections msg_;
};

class Init_ArucoDetections_header
{
public:
  Init_ArucoDetections_header()
  : msg_(::rosidl_runtime_cpp::MessageInitialization::SKIP)
  {}
  Init_ArucoDetections_detections header(::perception_msgs::msg::ArucoDetections::_header_type arg)
  {
    msg_.header = std::move(arg);
    return Init_ArucoDetections_detections(msg_);
  }

private:
  ::perception_msgs::msg::ArucoDetections msg_;
};

}  // namespace builder

}  // namespace msg

template<typename MessageType>
auto build();

template<>
inline
auto build<::perception_msgs::msg::ArucoDetections>()
{
  return perception_msgs::msg::builder::Init_ArucoDetections_header();
}

}  // namespace perception_msgs

#endif  // PERCEPTION_MSGS__MSG__DETAIL__ARUCO_DETECTIONS__BUILDER_HPP_
