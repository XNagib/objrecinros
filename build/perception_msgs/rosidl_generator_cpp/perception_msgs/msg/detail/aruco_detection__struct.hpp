// generated from rosidl_generator_cpp/resource/idl__struct.hpp.em
// with input from perception_msgs:msg/ArucoDetection.idl
// generated code does not contain a copyright notice

// IWYU pragma: private, include "perception_msgs/msg/aruco_detection.hpp"


#ifndef PERCEPTION_MSGS__MSG__DETAIL__ARUCO_DETECTION__STRUCT_HPP_
#define PERCEPTION_MSGS__MSG__DETAIL__ARUCO_DETECTION__STRUCT_HPP_

#include <algorithm>
#include <array>
#include <cstdint>
#include <memory>
#include <string>
#include <vector>

#include "rosidl_runtime_cpp/bounded_vector.hpp"
#include "rosidl_runtime_cpp/message_initialization.hpp"


// Include directives for member types
// Member 'header'
#include "std_msgs/msg/detail/header__struct.hpp"

#ifndef _WIN32
# define DEPRECATED__perception_msgs__msg__ArucoDetection __attribute__((deprecated))
#else
# define DEPRECATED__perception_msgs__msg__ArucoDetection __declspec(deprecated)
#endif

namespace perception_msgs
{

namespace msg
{

// message struct
template<class ContainerAllocator>
struct ArucoDetection_
{
  using Type = ArucoDetection_<ContainerAllocator>;

  explicit ArucoDetection_(rosidl_runtime_cpp::MessageInitialization _init = rosidl_runtime_cpp::MessageInitialization::ALL)
  : header(_init)
  {
    if (rosidl_runtime_cpp::MessageInitialization::ALL == _init ||
      rosidl_runtime_cpp::MessageInitialization::ZERO == _init)
    {
      this->id = 0l;
      this->detect_ms = 0.0f;
      this->callback_ms = 0.0f;
      this->end_to_end_ms = 0.0f;
      this->center_x = 0.0f;
      this->center_y = 0.0f;
      std::fill<typename std::array<float, 8>::iterator, float>(this->corners.begin(), this->corners.end(), 0.0f);
    }
  }

  explicit ArucoDetection_(const ContainerAllocator & _alloc, rosidl_runtime_cpp::MessageInitialization _init = rosidl_runtime_cpp::MessageInitialization::ALL)
  : header(_alloc, _init),
    corners(_alloc)
  {
    if (rosidl_runtime_cpp::MessageInitialization::ALL == _init ||
      rosidl_runtime_cpp::MessageInitialization::ZERO == _init)
    {
      this->id = 0l;
      this->detect_ms = 0.0f;
      this->callback_ms = 0.0f;
      this->end_to_end_ms = 0.0f;
      this->center_x = 0.0f;
      this->center_y = 0.0f;
      std::fill<typename std::array<float, 8>::iterator, float>(this->corners.begin(), this->corners.end(), 0.0f);
    }
  }

  // field types and members
  using _header_type =
    std_msgs::msg::Header_<ContainerAllocator>;
  _header_type header;
  using _id_type =
    int32_t;
  _id_type id;
  using _detect_ms_type =
    float;
  _detect_ms_type detect_ms;
  using _callback_ms_type =
    float;
  _callback_ms_type callback_ms;
  using _end_to_end_ms_type =
    float;
  _end_to_end_ms_type end_to_end_ms;
  using _center_x_type =
    float;
  _center_x_type center_x;
  using _center_y_type =
    float;
  _center_y_type center_y;
  using _corners_type =
    std::array<float, 8>;
  _corners_type corners;

  // setters for named parameter idiom
  Type & set__header(
    const std_msgs::msg::Header_<ContainerAllocator> & _arg)
  {
    this->header = _arg;
    return *this;
  }
  Type & set__id(
    const int32_t & _arg)
  {
    this->id = _arg;
    return *this;
  }
  Type & set__detect_ms(
    const float & _arg)
  {
    this->detect_ms = _arg;
    return *this;
  }
  Type & set__callback_ms(
    const float & _arg)
  {
    this->callback_ms = _arg;
    return *this;
  }
  Type & set__end_to_end_ms(
    const float & _arg)
  {
    this->end_to_end_ms = _arg;
    return *this;
  }
  Type & set__center_x(
    const float & _arg)
  {
    this->center_x = _arg;
    return *this;
  }
  Type & set__center_y(
    const float & _arg)
  {
    this->center_y = _arg;
    return *this;
  }
  Type & set__corners(
    const std::array<float, 8> & _arg)
  {
    this->corners = _arg;
    return *this;
  }

  // constant declarations

  // pointer types
  using RawPtr =
    perception_msgs::msg::ArucoDetection_<ContainerAllocator> *;
  using ConstRawPtr =
    const perception_msgs::msg::ArucoDetection_<ContainerAllocator> *;
  using SharedPtr =
    std::shared_ptr<perception_msgs::msg::ArucoDetection_<ContainerAllocator>>;
  using ConstSharedPtr =
    std::shared_ptr<perception_msgs::msg::ArucoDetection_<ContainerAllocator> const>;

  template<typename Deleter = std::default_delete<
      perception_msgs::msg::ArucoDetection_<ContainerAllocator>>>
  using UniquePtrWithDeleter =
    std::unique_ptr<perception_msgs::msg::ArucoDetection_<ContainerAllocator>, Deleter>;

  using UniquePtr = UniquePtrWithDeleter<>;

  template<typename Deleter = std::default_delete<
      perception_msgs::msg::ArucoDetection_<ContainerAllocator>>>
  using ConstUniquePtrWithDeleter =
    std::unique_ptr<perception_msgs::msg::ArucoDetection_<ContainerAllocator> const, Deleter>;
  using ConstUniquePtr = ConstUniquePtrWithDeleter<>;

  using WeakPtr =
    std::weak_ptr<perception_msgs::msg::ArucoDetection_<ContainerAllocator>>;
  using ConstWeakPtr =
    std::weak_ptr<perception_msgs::msg::ArucoDetection_<ContainerAllocator> const>;

  // pointer types similar to ROS 1, use SharedPtr / ConstSharedPtr instead
  // NOTE: Can't use 'using' here because GNU C++ can't parse attributes properly
  typedef DEPRECATED__perception_msgs__msg__ArucoDetection
    std::shared_ptr<perception_msgs::msg::ArucoDetection_<ContainerAllocator>>
    Ptr;
  typedef DEPRECATED__perception_msgs__msg__ArucoDetection
    std::shared_ptr<perception_msgs::msg::ArucoDetection_<ContainerAllocator> const>
    ConstPtr;

  // comparison operators
  bool operator==(const ArucoDetection_ & other) const
  {
    if (this->header != other.header) {
      return false;
    }
    if (this->id != other.id) {
      return false;
    }
    if (this->detect_ms != other.detect_ms) {
      return false;
    }
    if (this->callback_ms != other.callback_ms) {
      return false;
    }
    if (this->end_to_end_ms != other.end_to_end_ms) {
      return false;
    }
    if (this->center_x != other.center_x) {
      return false;
    }
    if (this->center_y != other.center_y) {
      return false;
    }
    if (this->corners != other.corners) {
      return false;
    }
    return true;
  }
  bool operator!=(const ArucoDetection_ & other) const
  {
    return !this->operator==(other);
  }
};  // struct ArucoDetection_

// alias to use template instance with default allocator
using ArucoDetection =
  perception_msgs::msg::ArucoDetection_<std::allocator<void>>;

// constant definitions

}  // namespace msg

}  // namespace perception_msgs

#endif  // PERCEPTION_MSGS__MSG__DETAIL__ARUCO_DETECTION__STRUCT_HPP_
