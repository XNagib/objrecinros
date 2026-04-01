// generated from rosidl_generator_c/resource/idl__functions.c.em
// with input from perception_msgs:msg/ArucoDetections.idl
// generated code does not contain a copyright notice
#include "perception_msgs/msg/detail/aruco_detections__functions.h"

#include <assert.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

#include "rcutils/allocator.h"


// Include directives for member types
// Member `header`
#include "std_msgs/msg/detail/header__functions.h"
// Member `detections`
#include "perception_msgs/msg/detail/aruco_detection__functions.h"

bool
perception_msgs__msg__ArucoDetections__init(perception_msgs__msg__ArucoDetections * msg)
{
  if (!msg) {
    return false;
  }
  // header
  if (!std_msgs__msg__Header__init(&msg->header)) {
    perception_msgs__msg__ArucoDetections__fini(msg);
    return false;
  }
  // detections
  if (!perception_msgs__msg__ArucoDetection__Sequence__init(&msg->detections, 0)) {
    perception_msgs__msg__ArucoDetections__fini(msg);
    return false;
  }
  // image_width
  // image_height
  return true;
}

void
perception_msgs__msg__ArucoDetections__fini(perception_msgs__msg__ArucoDetections * msg)
{
  if (!msg) {
    return;
  }
  // header
  std_msgs__msg__Header__fini(&msg->header);
  // detections
  perception_msgs__msg__ArucoDetection__Sequence__fini(&msg->detections);
  // image_width
  // image_height
}

bool
perception_msgs__msg__ArucoDetections__are_equal(const perception_msgs__msg__ArucoDetections * lhs, const perception_msgs__msg__ArucoDetections * rhs)
{
  if (!lhs || !rhs) {
    return false;
  }
  // header
  if (!std_msgs__msg__Header__are_equal(
      &(lhs->header), &(rhs->header)))
  {
    return false;
  }
  // detections
  if (!perception_msgs__msg__ArucoDetection__Sequence__are_equal(
      &(lhs->detections), &(rhs->detections)))
  {
    return false;
  }
  // image_width
  if (lhs->image_width != rhs->image_width) {
    return false;
  }
  // image_height
  if (lhs->image_height != rhs->image_height) {
    return false;
  }
  return true;
}

bool
perception_msgs__msg__ArucoDetections__copy(
  const perception_msgs__msg__ArucoDetections * input,
  perception_msgs__msg__ArucoDetections * output)
{
  if (!input || !output) {
    return false;
  }
  // header
  if (!std_msgs__msg__Header__copy(
      &(input->header), &(output->header)))
  {
    return false;
  }
  // detections
  if (!perception_msgs__msg__ArucoDetection__Sequence__copy(
      &(input->detections), &(output->detections)))
  {
    return false;
  }
  // image_width
  output->image_width = input->image_width;
  // image_height
  output->image_height = input->image_height;
  return true;
}

perception_msgs__msg__ArucoDetections *
perception_msgs__msg__ArucoDetections__create(void)
{
  rcutils_allocator_t allocator = rcutils_get_default_allocator();
  perception_msgs__msg__ArucoDetections * msg = (perception_msgs__msg__ArucoDetections *)allocator.allocate(sizeof(perception_msgs__msg__ArucoDetections), allocator.state);
  if (!msg) {
    return NULL;
  }
  memset(msg, 0, sizeof(perception_msgs__msg__ArucoDetections));
  bool success = perception_msgs__msg__ArucoDetections__init(msg);
  if (!success) {
    allocator.deallocate(msg, allocator.state);
    return NULL;
  }
  return msg;
}

void
perception_msgs__msg__ArucoDetections__destroy(perception_msgs__msg__ArucoDetections * msg)
{
  rcutils_allocator_t allocator = rcutils_get_default_allocator();
  if (msg) {
    perception_msgs__msg__ArucoDetections__fini(msg);
  }
  allocator.deallocate(msg, allocator.state);
}


bool
perception_msgs__msg__ArucoDetections__Sequence__init(perception_msgs__msg__ArucoDetections__Sequence * array, size_t size)
{
  if (!array) {
    return false;
  }
  rcutils_allocator_t allocator = rcutils_get_default_allocator();
  perception_msgs__msg__ArucoDetections * data = NULL;

  if (size) {
    data = (perception_msgs__msg__ArucoDetections *)allocator.zero_allocate(size, sizeof(perception_msgs__msg__ArucoDetections), allocator.state);
    if (!data) {
      return false;
    }
    // initialize all array elements
    size_t i;
    for (i = 0; i < size; ++i) {
      bool success = perception_msgs__msg__ArucoDetections__init(&data[i]);
      if (!success) {
        break;
      }
    }
    if (i < size) {
      // if initialization failed finalize the already initialized array elements
      for (; i > 0; --i) {
        perception_msgs__msg__ArucoDetections__fini(&data[i - 1]);
      }
      allocator.deallocate(data, allocator.state);
      return false;
    }
  }
  array->data = data;
  array->size = size;
  array->capacity = size;
  return true;
}

void
perception_msgs__msg__ArucoDetections__Sequence__fini(perception_msgs__msg__ArucoDetections__Sequence * array)
{
  if (!array) {
    return;
  }
  rcutils_allocator_t allocator = rcutils_get_default_allocator();

  if (array->data) {
    // ensure that data and capacity values are consistent
    assert(array->capacity > 0);
    // finalize all array elements
    for (size_t i = 0; i < array->capacity; ++i) {
      perception_msgs__msg__ArucoDetections__fini(&array->data[i]);
    }
    allocator.deallocate(array->data, allocator.state);
    array->data = NULL;
    array->size = 0;
    array->capacity = 0;
  } else {
    // ensure that data, size, and capacity values are consistent
    assert(0 == array->size);
    assert(0 == array->capacity);
  }
}

perception_msgs__msg__ArucoDetections__Sequence *
perception_msgs__msg__ArucoDetections__Sequence__create(size_t size)
{
  rcutils_allocator_t allocator = rcutils_get_default_allocator();
  perception_msgs__msg__ArucoDetections__Sequence * array = (perception_msgs__msg__ArucoDetections__Sequence *)allocator.allocate(sizeof(perception_msgs__msg__ArucoDetections__Sequence), allocator.state);
  if (!array) {
    return NULL;
  }
  bool success = perception_msgs__msg__ArucoDetections__Sequence__init(array, size);
  if (!success) {
    allocator.deallocate(array, allocator.state);
    return NULL;
  }
  return array;
}

void
perception_msgs__msg__ArucoDetections__Sequence__destroy(perception_msgs__msg__ArucoDetections__Sequence * array)
{
  rcutils_allocator_t allocator = rcutils_get_default_allocator();
  if (array) {
    perception_msgs__msg__ArucoDetections__Sequence__fini(array);
  }
  allocator.deallocate(array, allocator.state);
}

bool
perception_msgs__msg__ArucoDetections__Sequence__are_equal(const perception_msgs__msg__ArucoDetections__Sequence * lhs, const perception_msgs__msg__ArucoDetections__Sequence * rhs)
{
  if (!lhs || !rhs) {
    return false;
  }
  if (lhs->size != rhs->size) {
    return false;
  }
  for (size_t i = 0; i < lhs->size; ++i) {
    if (!perception_msgs__msg__ArucoDetections__are_equal(&(lhs->data[i]), &(rhs->data[i]))) {
      return false;
    }
  }
  return true;
}

bool
perception_msgs__msg__ArucoDetections__Sequence__copy(
  const perception_msgs__msg__ArucoDetections__Sequence * input,
  perception_msgs__msg__ArucoDetections__Sequence * output)
{
  if (!input || !output) {
    return false;
  }
  if (output->capacity < input->size) {
    const size_t allocation_size =
      input->size * sizeof(perception_msgs__msg__ArucoDetections);
    rcutils_allocator_t allocator = rcutils_get_default_allocator();
    perception_msgs__msg__ArucoDetections * data =
      (perception_msgs__msg__ArucoDetections *)allocator.reallocate(
      output->data, allocation_size, allocator.state);
    if (!data) {
      return false;
    }
    // If reallocation succeeded, memory may or may not have been moved
    // to fulfill the allocation request, invalidating output->data.
    output->data = data;
    for (size_t i = output->capacity; i < input->size; ++i) {
      if (!perception_msgs__msg__ArucoDetections__init(&output->data[i])) {
        // If initialization of any new item fails, roll back
        // all previously initialized items. Existing items
        // in output are to be left unmodified.
        for (; i-- > output->capacity; ) {
          perception_msgs__msg__ArucoDetections__fini(&output->data[i]);
        }
        return false;
      }
    }
    output->capacity = input->size;
  }
  output->size = input->size;
  for (size_t i = 0; i < input->size; ++i) {
    if (!perception_msgs__msg__ArucoDetections__copy(
        &(input->data[i]), &(output->data[i])))
    {
      return false;
    }
  }
  return true;
}
