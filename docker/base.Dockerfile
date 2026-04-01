FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive
SHELL ["/bin/bash", "-c"]

# Base OS tools first
RUN apt-get update && apt-get install -y \
    locales \
    tzdata \
    curl \
    gnupg2 \
    lsb-release \
    ca-certificates \
    software-properties-common \
    build-essential \
    git \
    wget \
    nano \
    vim \
    less \
    sudo \
    bash-completion \
    iproute2 \
    iputils-ping \
    net-tools \
    openssh-client \
    usbutils \
    udev \
    v4l-utils \
    python3 \
    python3-pip \
    python3-venv \
    python3-dev \
    python3-opencv \
    python3-numpy \
    python3-yaml \
    && rm -rf /var/lib/apt/lists/*

# Locale and timezone
RUN locale-gen en_US en_US.UTF-8 && \
    update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
ENV LANG=en_US.UTF-8
ENV LC_ALL=en_US.UTF-8
ENV TZ=Europe/Warsaw
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

# Enable universe and add the official ROS 2 apt source for Jazzy
RUN add-apt-repository universe -y && \
    apt-get update && apt-get install -y curl && \
    export ROS_APT_SOURCE_VERSION=$(curl -s https://api.github.com/repos/ros-infrastructure/ros-apt-source/releases/latest | grep -F "tag_name" | awk -F'"' '{print $4}') && \
    curl -L -o /tmp/ros2-apt-source.deb "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${ROS_APT_SOURCE_VERSION}/ros2-apt-source_${ROS_APT_SOURCE_VERSION}.$(. /etc/os-release && echo ${UBUNTU_CODENAME:-${VERSION_CODENAME}})_all.deb" && \
    dpkg -i /tmp/ros2-apt-source.deb && \
    rm -f /tmp/ros2-apt-source.deb

# ROS 2 Jazzy + dev tools
RUN apt-get update && apt-get install -y \
    ros-jazzy-ros-base \
    ros-dev-tools \
    ros-jazzy-image-transport \
    ros-jazzy-cv-bridge \
    ros-jazzy-camera-info-manager \
    ros-jazzy-camera-calibration \
    ros-jazzy-rmw-cyclonedds-cpp \
    && rm -rf /var/lib/apt/lists/*

# rosdep setup
RUN rosdep init 2>/dev/null || true && rosdep update || true

# Shell defaults
RUN echo "source /opt/ros/jazzy/setup.bash" >> /root/.bashrc && \
    echo "export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp" >> /root/.bashrc && \
    echo "export ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET" >> /root/.bashrc

WORKDIR /workspaces/ObjRecInROS
CMD ["/bin/bash"]