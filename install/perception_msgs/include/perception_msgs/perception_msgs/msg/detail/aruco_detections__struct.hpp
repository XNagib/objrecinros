// generated from rosidl_generator_cpp/resource/idl__struct.hpp.em
// with input from perception_msgs:msg/ArucoDetections.idl
// generated code does not contain a copyright notice

// IWYU pragma: private, include "perception_msgs/msg/aruco_detections.hpp"


#ifndef PERCEPTION_MSGS__MSG__DETAIL__ARUCO_DETECTIONS__STRUCT_HPP_
#define PERCEPTION_MSGS__MSG__DETAIL__ARUCO_DETECTIONS__STRUCT_HPP_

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
// Member 'detections'
#include "perception_msgs/msg/detail/aruco_detection__struct.hpp"

#ifndef _WIN32
# define DEPRECATED__perception_msgs__msg__ArucoDetections __attribute__((deprecated))
#else
# define DEPRECATED__perception_msgs__msg__ArucoDetections __declspec(deprecated)
#endif

namespace perception_msgs
{

namespace msg
{

// message struct
template<class ContainerAllocator>
struct ArucoDetections_
{
  using Type = ArucoDetections_<ContainerAllocator>;

  explicit ArucoDetections_(rosidl_runtime_cpp::MessageInitialization _init = rosidl_runtime_cpp::MessageInitialization::ALL)
  : header(_init)
  {
    if (rosidl_runtime_cpp::MessageInitialization::ALL == _init ||
      rosidl_runtime_cpp::MessageInitialization::ZERO == _init)
    {
      this->image_width = 0ul;
      this->image_height = 0ul;
    }
  }

  explicit ArucoDetections_(const ContainerAllocator & _alloc, rosidl_runtime_cpp::MessageInitialization _init = rosidl_runtime_cpp::MessageInitialization::ALL)
  : header(_alloc, _init)
  {
    if (rosidl_runtime_cpp::MessageInitialization::ALL == _init ||
      rosidl_runtime_cpp::MessageInitialization::ZERO == _init)
    {
      this->image_width = 0ul;
      this->image_height = 0ul;
    }
  }

  // field types and members
  using _header_type =
    std_msgs::msg::Header_<ContainerAllocator>;
  _header_type header;
  using _detections_type =
    std::vector<perception_msgs::msg::ArucoDetection_<ContainerAllocator>, typename std::allocator_traits<ContainerAllocator>::template rebind_alloc<perception_msgs::msg::ArucoDetection_<ContainerAllocator>>>;
  _detections_type detections;
  using _image_width_type =
    uint32_t;
  _image_width_type image_width;
  using _image_height_type =
    uint32_t;
  _image_height_type image_height;

  // setters for named parameter idiom
  Type & set__header(
    const std_msgs::msg::Header_<ContainerAllocator> & _arg)
  {
    this->header = _arg;
    return *this;
  }
  Type & set__detections(
    const std::vector<perception_msgs::msg::ArucoDetection_<ContainerAllocator>, typename std::allocator_traits<ContainerAllocator>::template rebind_alloc<perception_msgs::msg::ArucoDetection_<ContainerAllocator>>> & _arg)
  {
    this->detections = _arg;
    return *this;
  }
  Type & set__image_width(
    const uint32_t & _arg)
  {
    this->image_width = _arg;
    return *this;
  }
  Type & set__image_height(
    const uint32_t & _arg)
  {
    this->image_height = _arg;
    return *this;
  }

  // constant declarations

  // pointer types
  using RawPtr =
    perception_msgs::msg::ArucoDetections_<ContainerAllocator> *;
  using ConstRawPtr =
    const perception_msgs::msg::ArucoDetections_<ContainerAllocator> *;
  using SharedPtr =
    std::shared_ptr<perception_msgs::msg::ArucoDetections_<ContainerAllocator>>;
  using ConstSharedPtr =
    std::shared_ptr<perception_msgs::msg::ArucoDetections_<ContainerAllocator> const>;

  template<typename Deleter = std::default_delete<
      perception_msgs::msg::ArucoDetections_<ContainerAllocator>>>
  using UniquePtrWithDeleter =
    std::unique_ptr<perception_msgs::msg::ArucoDetections_<ContainerAllocator>, Deleter>;

  using UniquePtr = UniquePtrWithDeleter<>;

  template<typename Deleter = std::default_delete<
      perception_msgs::msg::ArucoDetections_<ContainerAllocator>>>
  using ConstUniquePtrWithDeleter =
    std::unique_ptr<perception_msgs::msg::ArucoDetections_<ContainerAllocator> const, Deleter>;
  using ConstUniquePtr = ConstUniquePtrWithDeleter<>;

  using WeakPtr =
    std::weak_ptr<perception_msgs::msg::ArucoDetections_<ContainerAllocator>>;
  using ConstWeakPtr =
    std::weak_ptr<perception_msgs::msg::ArucoDetections_<ContainerAllocator> const>;

  // pointer types similar to ROS 1, use SharedPtr / ConstSharedPtr instead
  // NOTE: Can't use 'using' here because GNU C++ can't parse attributes properly
  typedef DEPRECATED__perception_msgs__msg__ArucoDetections
    std::shared_ptr<perception_msgs::msg::ArucoDetections_<ContainerAllocator>>
    Ptr;
  typedef DEPRECATED__perception_msgs__msg__ArucoDetections
    std::shared_ptr<perception_msgs::msg::ArucoDetections_<ContainerAllocator> const>
    ConstPtr;

  // comparison operators
  bool operator==(const ArucoDetections_ & other) const
  {
    if (this->header != other.header) {
      return false;
    }
    if (this->detections != other.detections) {
      return false;
    }
    if (this->image_width != other.image_width) {
      return false;
    }
    if (this->image_height != other.image_height) {
      return false;
    }
    return true;
  }
  bool operator!=(const ArucoDetections_ & other) const
  {
    return !this->operator==(other);
  }
};  // struct ArucoDetections_

// alias to use template instance with default allocator
using ArucoDetections =
  perception_msgs::msg::ArucoDetections_<std::allocator<void>>;

// constant definitions

}  // namespace msg

}  // namespace perception_msgs

#endif  // PERCEPTION_MSGS__MSG__DETAIL__ARUCO_DETECTIONS__STRUCT_HPP_
