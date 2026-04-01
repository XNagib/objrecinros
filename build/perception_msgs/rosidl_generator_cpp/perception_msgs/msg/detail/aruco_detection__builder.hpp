// generated from rosidl_generator_cpp/resource/idl__builder.hpp.em
// with input from perception_msgs:msg/ArucoDetection.idl
// generated code does not contain a copyright notice

// IWYU pragma: private, include "perception_msgs/msg/aruco_detection.hpp"


#ifndef PERCEPTION_MSGS__MSG__DETAIL__ARUCO_DETECTION__BUILDER_HPP_
#define PERCEPTION_MSGS__MSG__DETAIL__ARUCO_DETECTION__BUILDER_HPP_

#include <algorithm>
#include <utility>

#include "perception_msgs/msg/detail/aruco_detection__struct.hpp"
#include "rosidl_runtime_cpp/message_initialization.hpp"


namespace perception_msgs
{

namespace msg
{

namespace builder
{

class Init_ArucoDetection_corners
{
public:
  explicit Init_ArucoDetection_corners(::perception_msgs::msg::ArucoDetection & msg)
  : msg_(msg)
  {}
  ::perception_msgs::msg::ArucoDetection corners(::perception_msgs::msg::ArucoDetection::_corners_type arg)
  {
    msg_.corners = std::move(arg);
    return std::move(msg_);
  }

private:
  ::perception_msgs::msg::ArucoDetection msg_;
};

class Init_ArucoDetection_center_y
{
public:
  explicit Init_ArucoDetection_center_y(::perception_msgs::msg::ArucoDetection & msg)
  : msg_(msg)
  {}
  Init_ArucoDetection_corners center_y(::perception_msgs::msg::ArucoDetection::_center_y_type arg)
  {
    msg_.center_y = std::move(arg);
    return Init_ArucoDetection_corners(msg_);
  }

private:
  ::perception_msgs::msg::ArucoDetection msg_;
};

class Init_ArucoDetection_center_x
{
public:
  explicit Init_ArucoDetection_center_x(::perception_msgs::msg::ArucoDetection & msg)
  : msg_(msg)
  {}
  Init_ArucoDetection_center_y center_x(::perception_msgs::msg::ArucoDetection::_center_x_type arg)
  {
    msg_.center_x = std::move(arg);
    return Init_ArucoDetection_center_y(msg_);
  }

private:
  ::perception_msgs::msg::ArucoDetection msg_;
};

class Init_ArucoDetection_end_to_end_ms
{
public:
  explicit Init_ArucoDetection_end_to_end_ms(::perception_msgs::msg::ArucoDetection & msg)
  : msg_(msg)
  {}
  Init_ArucoDetection_center_x end_to_end_ms(::perception_msgs::msg::ArucoDetection::_end_to_end_ms_type arg)
  {
    msg_.end_to_end_ms = std::move(arg);
    return Init_ArucoDetection_center_x(msg_);
  }

private:
  ::perception_msgs::msg::ArucoDetection msg_;
};

class Init_ArucoDetection_callback_ms
{
public:
  explicit Init_ArucoDetection_callback_ms(::perception_msgs::msg::ArucoDetection & msg)
  : msg_(msg)
  {}
  Init_ArucoDetection_end_to_end_ms callback_ms(::perception_msgs::msg::ArucoDetection::_callback_ms_type arg)
  {
    msg_.callback_ms = std::move(arg);
    return Init_ArucoDetection_end_to_end_ms(msg_);
  }

private:
  ::perception_msgs::msg::ArucoDetection msg_;
};

class Init_ArucoDetection_detect_ms
{
public:
  explicit Init_ArucoDetection_detect_ms(::perception_msgs::msg::ArucoDetection & msg)
  : msg_(msg)
  {}
  Init_ArucoDetection_callback_ms detect_ms(::perception_msgs::msg::ArucoDetection::_detect_ms_type arg)
  {
    msg_.detect_ms = std::move(arg);
    return Init_ArucoDetection_callback_ms(msg_);
  }

private:
  ::perception_msgs::msg::ArucoDetection msg_;
};

class Init_ArucoDetection_id
{
public:
  explicit Init_ArucoDetection_id(::perception_msgs::msg::ArucoDetection & msg)
  : msg_(msg)
  {}
  Init_ArucoDetection_detect_ms id(::perception_msgs::msg::ArucoDetection::_id_type arg)
  {
    msg_.id = std::move(arg);
    return Init_ArucoDetection_detect_ms(msg_);
  }

private:
  ::perception_msgs::msg::ArucoDetection msg_;
};

class Init_ArucoDetection_header
{
public:
  Init_ArucoDetection_header()
  : msg_(::rosidl_runtime_cpp::MessageInitialization::SKIP)
  {}
  Init_ArucoDetection_id header(::perception_msgs::msg::ArucoDetection::_header_type arg)
  {
    msg_.header = std::move(arg);
    return Init_ArucoDetection_id(msg_);
  }

private:
  ::perception_msgs::msg::ArucoDetection msg_;
};

}  // namespace builder

}  // namespace msg

template<typename MessageType>
auto build();

template<>
inline
auto build<::perception_msgs::msg::ArucoDetection>()
{
  return perception_msgs::msg::builder::Init_ArucoDetection_header();
}

}  // namespace perception_msgs

#endif  // PERCEPTION_MSGS__MSG__DETAIL__ARUCO_DETECTION__BUILDER_HPP_
