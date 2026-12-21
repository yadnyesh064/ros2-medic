from setuptools import find_packages, setup

package_name = 'rosmedic'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    package_data={'rosmedic': ['rules/*.yaml']},
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools', 'pyyaml'],
    zip_safe=False,
    maintainer='Yadnyesh Pardeshi',
    maintainer_email='you@example.com',
    description='ros2 medic: find, explain and auto-fix common ROS 2 problems',
    license='MIT',
    entry_points={
        'console_scripts': ['rosmedic = rosmedic.cli:main'],
        'ros2cli.command': ['medic = rosmedic.command:MedicCommand'],
    },
)
