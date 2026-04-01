FROM objrecinros-base:latest

ENV DEBIAN_FRONTEND=noninteractive
SHELL ["/bin/bash", "-c"]

RUN apt-get update && apt-get install -y \
    python3-tk \
    python3-pytest \
    python3-pytest-cov \
    python3-setuptools \
    python3-pandas \
    python3-matplotlib \
    ros-jazzy-rqt \
    ros-jazzy-rqt-common-plugins \
    ros-jazzy-rviz2 \
    ros-jazzy-tf2-tools \
    ros-jazzy-tf-transformations \
    && rm -rf /var/lib/apt/lists/*

RUN echo "source /opt/ros/jazzy/setup.bash" >> /root/.bashrc

WORKDIR /workspaces/ObjRecInROS
CMD ["/bin/bash"]