// generated from rosidl_generator_c/resource/idl__functions.c.em
// with input from perception_msgs:msg/ArucoDetection.idl
// generated code does not contain a copyright notice
#include "perception_msgs/msg/detail/aruco_detection__functions.h"

#include <assert.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

#include "rcutils/allocator.h"


// Include directives for member types
// Member `header`
#include "std_msgs/msg/detail/header__functions.h"

bool
perception_msgs__msg__ArucoDetection__init(perception_msgs__msg__ArucoDetection * msg)
{
  if (!msg) {
    return false;
  }
  // header
  if (!std_msgs__msg__Header__init(&msg->header)) {
    perception_msgs__msg__ArucoDetection__fini(msg);
    return false;
  }
  // id
  // detect_ms
  // callback_ms
  // end_to_end_ms
  // center_x
  // center_y
  // corners
  return true;
}

void
perception_msgs__msg__ArucoDetection__fini(perception_msgs__msg__ArucoDetection * msg)
{
  if (!msg) {
    return;
  }
  // header
  std_msgs__msg__Header__fini(&msg->header);
  // id
  // detect_ms
  // callback_ms
  // end_to_end_ms
  // center_x
  // center_y
  // corners
}

bool
perception_msgs__msg__ArucoDetection__are_equal(const perception_msgs__msg__ArucoDetection * lhs, const perception_msgs__msg__ArucoDetection * rhs)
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
  // id
  if (lhs->id != rhs->id) {
    return false;
  }
  // detect_ms
  if (lhs->detect_ms != rhs->detect_ms) {
    return false;
  }
  // callback_ms
  if (lhs->callback_ms != rhs->callback_ms) {
    return false;
  }
  // end_to_end_ms
  if (lhs->end_to_end_ms != rhs->end_to_end_ms) {
    return false;
  }
  // center_x
  if (lhs->center_x != rhs->center_x) {
    return false;
  }
  // center_y
  if (lhs->center_y != rhs->center_y) {
    return false;
  }
  // corners
  for (size_t i = 0; i < 8; ++i) {
    if (lhs->corners[i] != rhs->corners[i]) {
      return false;
    }
  }
  return true;
}

bool
perception_msgs__msg__ArucoDetection__copy(
  const perception_msgs__msg__ArucoDetection * input,
  perception_msgs__msg__ArucoDetection * output)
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
  // id
  output->id = input->id;
  // detect_ms
  output->detect_ms = input->detect_ms;
  // callback_ms
  output->callback_ms = input->callback_ms;
  // end_to_end_ms
  output->end_to_end_ms = input->end_to_end_ms;
  // center_x
  output->center_x = input->center_x;
  // center_y
  output->center_y = input->center_y;
  // corners
  for (size_t i = 0; i < 8; ++i) {
    output->corners[i] = input->corners[i];
  }
  return true;
}

perception_msgs__msg__ArucoDetection *
perception_msgs__msg__ArucoDetection__create(void)
{
  rcutils_allocator_t allocator = rcutils_get_default_allocator();
  perception_msgs__msg__ArucoDetection * msg = (perception_msgs__msg__ArucoDetection *)allocator.allocate(sizeof(perception_msgs__msg__ArucoDetection), allocator.state);
  if (!msg) {
    return NULL;
  }
  memset(msg, 0, sizeof(perception_msgs__msg__ArucoDetection));
  bool success = perception_msgs__msg__ArucoDetection__init(msg);
  if (!success) {
    allocator.deallocate(msg, allocator.state);
    return NULL;
  }
  return msg;
}

void
perception_msgs__msg__ArucoDetection__destroy(perception_msgs__msg__ArucoDetection * msg)
{
  rcutils_allocator_t allocator = rcutils_get_default_allocator();
  if (msg) {
    perception_msgs__msg__ArucoDetection__fini(msg);
  }
  allocator.deallocate(msg, allocator.state);
}


bool
perception_msgs__msg__ArucoDetection__Sequence__init(perception_msgs__msg__ArucoDetection__Sequence * array, size_t size)
{
  if (!array) {
    return false;
  }
  rcutils_allocator_t allocator = rcutils_get_default_allocator();
  perception_msgs__msg__ArucoDetection * data = NULL;

  if (size) {
    data = (perception_msgs__msg__ArucoDetection *)allocator.zero_allocate(size, sizeof(perception_msgs__msg__ArucoDetection), allocator.state);
    if (!data) {
      return false;
    }
    // initialize all array elements
    size_t i;
    for (i = 0; i < size; ++i) {
      bool success = perception_msgs__msg__ArucoDetection__init(&data[i]);
      if (!success) {
        break;
      }
    }
    if (i < size) {
      // if initialization failed finalize the already initialized array elements
      for (; i > 0; --i) {
        perception_msgs__msg__ArucoDetection__fini(&data[i - 1]);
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
perception_msgs__msg__ArucoDetection__Sequence__fini(perception_msgs__msg__ArucoDetection__Sequence * array)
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
      perception_msgs__msg__ArucoDetection__fini(&array->data[i]);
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

perception_msgs__msg__ArucoDetection__Sequence *
perception_msgs__msg__ArucoDetection__Sequence__create(size_t size)
{
  rcutils_allocator_t allocator = rcutils_get_default_allocator();
  perception_msgs__msg__ArucoDetection__Sequence * array = (perception_msgs__msg__ArucoDetection__Sequence *)allocator.allocate(sizeof(perception_msgs__msg__ArucoDetection__Sequence), allocator.state);
  if (!array) {
    return NULL;
  }
  bool success = perception_msgs__msg__ArucoDetection__Sequence__init(array, size);
  if (!success) {
    allocator.deallocate(array, allocator.state);
    return NULL;
  }
  return array;
}

void
perception_msgs__msg__ArucoDetection__Sequence__destroy(perception_msgs__msg__ArucoDetection__Sequence * array)
{
  rcutils_allocator_t allocator = rcutils_get_default_allocator();
  if (array) {
    perception_msgs__msg__ArucoDetection__Sequence__fini(array);
  }
  allocator.deallocate(array, allocator.state);
}

bool
perception_msgs__msg__ArucoDetection__Sequence__are_equal(const perception_msgs__msg__ArucoDetection__Sequence * lhs, const perception_msgs__msg__ArucoDetection__Sequence * rhs)
{
  if (!lhs || !rhs) {
    return false;
  }
  if (lhs->size != rhs->size) {
    return false;
  }
  for (size_t i = 0; i < lhs->size; ++i) {
    if (!perception_msgs__msg__ArucoDetection__are_equal(&(lhs->data[i]), &(rhs->data[i]))) {
      return false;
    }
  }
  return true;
}

bool
perception_msgs__msg__ArucoDetection__Sequence__copy(
  const perception_msgs__msg__ArucoDetection__Sequence * input,
  perception_msgs__msg__ArucoDetection__Sequence * output)
{
  if (!input || !output) {
    return false;
  }
  if (output->capacity < input->size) {
    const size_t allocation_size =
      input->size * sizeof(perception_msgs__msg__ArucoDetection);
    rcutils_allocator_t allocator = rcutils_get_default_allocator();
    perception_msgs__msg__ArucoDetection * data =
      (perception_msgs__msg__ArucoDetection *)allocator.reallocate(
      output->data, allocation_size, allocator.state);
    if (!data) {
      return false;
    }
    // If reallocation succeeded, memory may or may not have been moved
    // to fulfill the allocation request, invalidating output->data.
    output->data = data;
    for (size_t i = output->capacity; i < input->size; ++i) {
      if (!perception_msgs__msg__ArucoDetection__init(&output->data[i])) {
        // If initialization of any new item fails, roll back
        // all previously initialized items. Existing items
        // in output are to be left unmodified.
        for (; i-- > output->capacity; ) {
          perception_msgs__msg__ArucoDetection__fini(&output->data[i]);
        }
        return false;
      }
    }
    output->capacity = input->size;
  }
  output->size = input->size;
  for (size_t i = 0; i < input->size; ++i) {
    if (!perception_msgs__msg__ArucoDetection__copy(
        &(input->data[i]), &(output->data[i])))
    {
      return false;
    }
  }
  return true;
}
