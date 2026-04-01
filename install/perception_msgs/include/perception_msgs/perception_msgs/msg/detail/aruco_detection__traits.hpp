// generated from rosidl_generator_cpp/resource/idl__traits.hpp.em
// with input from perception_msgs:msg/ArucoDetection.idl
// generated code does not contain a copyright notice

// IWYU pragma: private, include "perception_msgs/msg/aruco_detection.hpp"


#ifndef PERCEPTION_MSGS__MSG__DETAIL__ARUCO_DETECTION__TRAITS_HPP_
#define PERCEPTION_MSGS__MSG__DETAIL__ARUCO_DETECTION__TRAITS_HPP_

#include <stdint.h>

#include <sstream>
#include <string>
#include <type_traits>

#include "perception_msgs/msg/detail/aruco_detection__struct.hpp"
#include "rosidl_runtime_cpp/traits.hpp"

// Include directives for member types
// Member 'header'
#include "std_msgs/msg/detail/header__traits.hpp"

namespace perception_msgs
{

namespace msg
{

inline void to_flow_style_yaml(
  const ArucoDetection & msg,
  std::ostream & out)
{
  out << "{";
  // member: header
  {
    out << "header: ";
    to_flow_style_yaml(msg.header, out);
    out << ", ";
  }

  // member: id
  {
    out << "id: ";
    rosidl_generator_traits::value_to_yaml(msg.id, out);
    out << ", ";
  }

  // member: detect_ms
  {
    out << "detect_ms: ";
    rosidl_generator_traits::value_to_yaml(msg.detect_ms, out);
    out << ", ";
  }

  // member: callback_ms
  {
    out << "callback_ms: ";
    rosidl_generator_traits::value_to_yaml(msg.callback_ms, out);
    out << ", ";
  }

  // member: end_to_end_ms
  {
    out << "end_to_end_ms: ";
    rosidl_generator_traits::value_to_yaml(msg.end_to_end_ms, out);
    out << ", ";
  }

  // member: center_x
  {
    out << "center_x: ";
    rosidl_generator_traits::value_to_yaml(msg.center_x, out);
    out << ", ";
  }

  // member: center_y
  {
    out << "center_y: ";
    rosidl_generator_traits::value_to_yaml(msg.center_y, out);
    out << ", ";
  }

  // member: corners
  {
    if (msg.corners.size() == 0) {
      out << "corners: []";
    } else {
      out << "corners: [";
      size_t pending_items = msg.corners.size();
      for (auto item : msg.corners) {
        rosidl_generator_traits::value_to_yaml(item, out);
        if (--pending_items > 0) {
          out << ", ";
        }
      }
      out << "]";
    }
  }
  out << "}";
}  // NOLINT(readability/fn_size)

inline void to_block_style_yaml(
  const ArucoDetection & msg,
  std::ostream & out, size_t indentation = 0)
{
  // member: header
  {
    if (indentation > 0) {
      out << std::string(indentation, ' ');
    }
    out << "header:\n";
    to_block_style_yaml(msg.header, out, indentation + 2);
  }

  // member: id
  {
    if (indentation > 0) {
      out << std::string(indentation, ' ');
    }
    out << "id: ";
    rosidl_generator_traits::value_to_yaml(msg.id, out);
    out << "\n";
  }

  // member: detect_ms
  {
    if (indentation > 0) {
      out << std::string(indentation, ' ');
    }
    out << "detect_ms: ";
    rosidl_generator_traits::value_to_yaml(msg.detect_ms, out);
    out << "\n";
  }

  // member: callback_ms
  {
    if (indentation > 0) {
      out << std::string(indentation, ' ');
    }
    out << "callback_ms: ";
    rosidl_generator_traits::value_to_yaml(msg.callback_ms, out);
    out << "\n";
  }

  // member: end_to_end_ms
  {
    if (indentation > 0) {
      out << std::string(indentation, ' ');
    }
    out << "end_to_end_ms: ";
    rosidl_generator_traits::value_to_yaml(msg.end_to_end_ms, out);
    out << "\n";
  }

  // member: center_x
  {
    if (indentation > 0) {
      out << std::string(indentation, ' ');
    }
    out << "center_x: ";
    rosidl_generator_traits::value_to_yaml(msg.center_x, out);
    out << "\n";
  }

  // member: center_y
  {
    if (indentation > 0) {
      out << std::string(indentation, ' ');
    }
    out << "center_y: ";
    rosidl_generator_traits::value_to_yaml(msg.center_y, out);
    out << "\n";
  }

  // member: corners
  {
    if (indentation > 0) {
      out << std::string(indentation, ' ');
    }
    if (msg.corners.size() == 0) {
      out << "corners: []\n";
    } else {
      out << "corners:\n";
      for (auto item : msg.corners) {
        if (indentation > 0) {
          out << std::string(indentation, ' ');
        }
        out << "- ";
        rosidl_generator_traits::value_to_yaml(item, out);
        out << "\n";
      }
    }
  }
}  // NOLINT(readability/fn_size)

inline std::string to_yaml(const ArucoDetection & msg, bool use_flow_style = false)
{
  std::ostringstream out;
  if (use_flow_style) {
    to_flow_style_yaml(msg, out);
  } else {
    to_block_style_yaml(msg, out);
  }
  return out.str();
}

}  // namespace msg

}  // namespace perception_msgs

namespace rosidl_generator_traits
{

[[deprecated("use perception_msgs::msg::to_block_style_yaml() instead")]]
inline void to_yaml(
  const perception_msgs::msg::ArucoDetection & msg,
  std::ostream & out, size_t indentation = 0)
{
  perception_msgs::msg::to_block_style_yaml(msg, out, indentation);
}

[[deprecated("use perception_msgs::msg::to_yaml() instead")]]
inline std::string to_yaml(const perception_msgs::msg::ArucoDetection & msg)
{
  return perception_msgs::msg::to_yaml(msg);
}

template<>
inline const char * data_type<perception_msgs::msg::ArucoDetection>()
{
  return "perception_msgs::msg::ArucoDetection";
}

template<>
inline const char * name<perception_msgs::msg::ArucoDetection>()
{
  return "perception_msgs/msg/ArucoDetection";
}

template<>
struct has_fixed_size<perception_msgs::msg::ArucoDetection>
  : std::integral_constant<bool, has_fixed_size<std_msgs::msg::Header>::value> {};

template<>
struct has_bounded_size<perception_msgs::msg::ArucoDetection>
  : std::integral_constant<bool, has_bounded_size<std_msgs::msg::Header>::value> {};

template<>
struct is_message<perception_msgs::msg::ArucoDetection>
  : std::true_type {};

}  // namespace rosidl_generator_traits

#endif  // PERCEPTION_MSGS__MSG__DETAIL__ARUCO_DETECTION__TRAITS_HPP_
