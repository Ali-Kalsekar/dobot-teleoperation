# Paper report

For each of the 44 papers in this folder: the authors' abstract, the problem they set out to solve, what they achieved, and why it matters to this Dobot CR teleoperation project.

**How this was made.** Titles, authors, years and abstracts come verbatim from the arXiv API. The *problem* and *achieved* sections are my summaries, written from the abstract plus the introduction and conclusion text pulled from each PDF. I did not read the papers in full. Numbers are as the papers state them; where the abstract and the conclusion disagree, both are given. Five entries (2301.04317, 1910.03135, 2105.04830, 2403.12945, 2402.12002) rest on the abstract alone because the conclusion could not be extracted from the PDF text.

**Correction to INDEX.md.** Some one-line notes in INDEX.md were written from search snippets before I read the papers and were off (for example 2203.08343 is an AR headset study, not gamepad jogging, and 2409.15095 is a mobile-manipulation method, not a plain arm-joystick paper). The *relevance* line in this report replaces them.

## Contents

- **cobot and gamepad teleoperation** (11)
  - 2511.07720 - Empowering Robot Teleoperation: Exploring the Synergies Between Devices and Manipulator Controllers in a Comparative Study
  - 2409.15095 - Whole-Body Teleoperation for Mobile Manipulation at Zero Added Cost
  - 2203.08343 - Design and Evaluation of an Augmented Reality Head-Mounted Display Interface for Human Robot Teams Collaborating in Physically Shared Manufacturing Tasks
  - 2509.05547 - TeleopLab: Accessible and Intuitive Teleoperation of a Robotic Manipulator for Remote Labs
  - 2402.12002 - Mixed-Reality-Guided Teleoperation of a Collaborative Robot for Surgical Procedures
  - 2509.11783 - Augmented Reality-Enhanced Robot Teleoperation for Collecting User Demonstrations
  - 2406.02171 - A Multipurpose Interface for Close- and Far-Proximity Control of Mobile Collaborative Robots
  - 2304.06777 - Online Recognition of Incomplete Gesture Data to Interface Collaborative Robots
  - 2309.10579 - TELESIM: A Modular and Plug-and-Play Framework for Robotic Arm Teleoperation using a Digital Twin
  - 2409.08964 - IMMERTWIN: A Mixed Reality Framework for Enhanced Robotic Arm Teleoperation
  - 2301.04317 - Teleoperation of Humanoid Robots: A Survey
- **vision hand tracking** (8)
  - 2006.10214 - MediaPipe Hands: On-device Real-time Hand Tracking
  - 1910.03135 - DexPilot: Vision Based Teleoperation of Dexterous Robotic Hand-Arm System
  - 2307.04577 - AnyTeleop: A General Vision-Based Dexterous Robot Arm-Hand Teleoperation System
  - 2204.12490 - From One Hand to Multiple Hands: Imitation Learning for Dexterous Manipulation from Single-Camera Teleoperation
  - 2508.14994 - A Vision-Based Shared-Control Teleoperation Scheme for Controlling the Robotic Arm of a Four-Legged Robot
  - 2510.14771 - Open TeleDex: A Hardware-Agnostic Teleoperation System for Imitation Learning based Dexterous Manipulation
  - 2603.17065 - TeleDex: Accessible Dexterous Teleoperation
  - 2608.16572 - ViHaTeleop: A Low-Cost, Lightweight Visual-Haptic Teleoperation System for Dexterous Manipulation Learning
- **smartphone and wearable teleoperation** (4)
  - 2605.01948 - Phone2Act: A Low-Cost, Hardware-Agnostic Teleoperation System for Scalable VLA Data Collection
  - 2605.19138 - COBALT: Crowdsourcing Robot Learning via Cloud-Based Teleoperation with Smartphones
  - 2403.07199 - iRoCo: Intuitive Robot Control From Anywhere Using a Smartwatch
  - 2603.07672 - Low-Cost Teleoperation Extension for Mobile Manipulators
- **leader follower and VR** (10)
  - 2309.13037 - GELLO: A General, Low-Cost, and Intuitive Teleoperation Framework for Robot Manipulators
  - 2304.13705 - Learning Fine-Grained Bimanual Manipulation with Low-Cost Hardware
  - 2405.02292 - ALOHA 2: An Enhanced Low-Cost Hardware for Bimanual Teleoperation
  - 2401.02117 - Mobile ALOHA: Learning Bimanual Mobile Manipulation with Low-Cost Whole-Body Teleoperation
  - 2509.02437 - U-ARM : Ultra low-cost general teleoperation interface for robot manipulation
  - 2603.20129 - KUKAloha: A General, Low-Cost, and Shared-Control based Teleoperation Framework for Construction Robot Arm
  - 2407.01512 - Open-TeleVision: Teleoperation with Immersive Active Visual Feedback
  - 2407.03162 - Bunny-VisionPro: Real-Time Bimanual Dexterous Teleoperation for Imitation Learning
  - 2509.14349 - LeVR: A Modular VR Teleoperation Framework for Imitation Learning in Dexterous Manipulation
  - 2512.14270 - CaFe-TeleVision: A Coarse-to-Fine Teleoperation System with Immersive Situated Visualization for Enhanced Ergonomics
- **trajectory ik safety shared control** (6)
  - 2105.04830 - Jerk-limited Real-time Trajectory Generation with Arbitrary Target States
  - 2603.00759 - Online Generation of Collision-Free Trajectories in Dynamic Environments
  - 2403.13177 - User-customizable Shared Control for Robot Teleoperation via Virtual Reality
  - 2402.02758 - Effects of Shared Control on Cognitive Load and Trust in Teleoperated Trajectory Tracking
  - 2506.23624 - Towards Universal Shared Control in Teleoperation Without Haptic Feedback
  - 2102.05414 - Manipulability optimization for multi-arm teleoperation
- **imitation learning and datasets** (5)
  - 2303.04137 - Diffusion Policy: Visuomotor Policy Learning via Action Diffusion
  - 2402.10329 - Universal Manipulation Interface: In-The-Wild Robot Teaching Without In-The-Wild Robots
  - 2403.12945 - DROID: A Large-Scale In-The-Wild Robot Manipulation Dataset
  - 2503.07017 - How to Train Your Robots? The Impact of Demonstration Modality on Imitation Learning
  - 2211.03020 - Leveraging Haptic Feedback to Improve Data Quality and Quantity for Deep Imitation Learning Models


---

## Cobot and gamepad teleoperation

### 1. Empowering Robot Teleoperation: Exploring the Synergies Between Devices and Manipulator Controllers in a Comparative Study

Yuxuan Zhao, Yuanchen Tang, Jindi Zhang, Hongyu Yu - 2025 - [arXiv:2511.07720](https://arxiv.org/abs/2511.07720) - `research_papers/1_cobot_and_gamepad_teleoperation/2511.07720_empowering_robot_teleoperation_exploring_the_synergies_betwe.pdf`

**Abstract.** Robot learning empowers the robot system with human brain-like intelligence to autonomously acquire and adapt skills through experience, enhancing flexibility and adaptability in various environments. Aimed at achieving a similar level of capability in large language models (LLMs) for embodied intelligence, data quality plays a crucial role in training a foundational model with diverse robot skills. In this study, we investigate the collection of data for manipulation tasks using teleoperation devices. Different devices yield varying effects when paired with corresponding controller strategies, including position-based inverse kinematic (IK) control, torque-based inverse dynamic (ID) control, and optimization-based compliant control. Analysis of experimental results suggests the importance of the relationship between teleoperation devices and controllers for real tasks.

**Problem statement.** The quality of teleoperated demonstration data depends on how an input device is paired with the robot's low-level controller, but that pairing is rarely studied. The setting is manipulation in a power-grid scenario.

**What they achieved.** Compared a Rokoko motion-capture suit with a camera-based system, and three controllers (position-based inverse kinematics, torque-based inverse dynamics, multi-objective quadratic programming). Mocap beat the camera in real-time performance, data completeness and pose calibration, while the camera is cheaper and works outdoors. Across the controllers there is a trade-off: compliance improves from IK to ID to QP while trajectory-tracking accuracy falls.

**Relevance to this project.** Backs the choice of position-based IK control for precise tracking, and shows that camera input is the less accurate but cheaper option.

### 2. Whole-Body Teleoperation for Mobile Manipulation at Zero Added Cost

Daniel Honerkamp, Harsh Mahesheka, Jan Ole von Hartz, Tim Welschehold et al. - 2024 - [arXiv:2409.15095](https://arxiv.org/abs/2409.15095) - `research_papers/1_cobot_and_gamepad_teleoperation/2409.15095_whole_body_teleoperation_for_mobile_manipulation_at_zero_add.pdf`

**Abstract.** Demonstration data plays a key role in learning complex behaviors and training robotic foundation models. While effective control interfaces exist for static manipulators, data collection remains cumbersome and time intensive for mobile manipulators due to their large number of degrees of freedom. While specialized hardware, avatars, or motion tracking can enable whole-body control, these approaches are either expensive, robot-specific, or suffer from the embodiment mismatch between robot and human demonstrator. In this work, we present MoMa-Teleop, a novel teleoperation method that infers end-effector motions from existing interfaces and delegates the base motions to a previously developed reinforcement learning agent, leaving the operator to focus fully on the task-relevant end-effector motions. This enables whole-body teleoperation of mobile manipulators with no additional hardware or setup costs via standard interfaces such as joysticks or hand guidance. Moreover, the operator is not bound to a tracked workspace and can move freely with the robot over spatially extended tasks. We demonstrate that our approach results in a significant reduction in task completion time across a variety of robots and tasks. As the generated data covers diverse whole-body motions without embodiment mismatch, it enables efficient imitation learning. By focusing on task-specific end-effector motions, our approach learns skills that transfer to unseen settings, such as new obstacles or changed object positions, from as little as five demonstrations. We make code and videos available at https://moma-teleop.cs.uni-freiburg.de.

**Problem statement.** Mobile manipulators have too many degrees of freedom for joysticks or keyboards. Whole-body teleoperation normally needs expensive, robot-specific hardware or motion tracking, and suffers from human/robot embodiment mismatch.

**What they achieved.** MoMa-Teleop takes end-effector motion from an ordinary interface (joystick or hand guidance) and hands the base motion to a reinforcement-learning agent, so the operator only thinks about the end effector. It cut task completion time across several robots and tasks, and learned skills from as few as five demonstrations.

**Relevance to this project.** Shows that plain joystick commands in end-effector space are a valid teleoperation route, which is what the controller app does. (An earlier note in INDEX.md described this paper loosely; the description here is the corrected one.)

### 3. Design and Evaluation of an Augmented Reality Head-Mounted Display Interface for Human Robot Teams Collaborating in Physically Shared Manufacturing Tasks

Wesley P Chan, Geoffrey Hanks, Maram Sakr, Haomiao Zhang et al. - 2022 - [arXiv:2203.08343](https://arxiv.org/abs/2203.08343) - `research_papers/1_cobot_and_gamepad_teleoperation/2203.08343_design_and_evaluation_of_an_augmented_reality_head_mounted_d.pdf`

**Abstract.** We provide an experimental evaluation of a wearable augmented reality (AR) system we have developed for human-robot teams working on tasks requiring collaboration in shared physical workspace. Recent advances in AR technology have facilitated the development of more intuitive user interfaces for many human-robot interaction applications. While it has been anticipated that AR can provided a more intuitive interface to robot assistants helping human workers in various manufacturing scenarios, existing studies in robotics have been largely limited to teleoperation and programming. Industry 5.0 envisions cooperation between human and robot working in teams. Indeed, there exist many industrial task that can benefit from human-robot collaboration. A prime example is high-value composite manufacturing. Working with our industry partner towards this example application, we evaluated our AR interface design for shared physical workspace collaboration in human-robot teams. We conducted a multi-dimensional analysis of our interface using establish metrics. Results from our user study (n=26) show that subjectively, the AR interface feels more novel and a standard joystick interface feels more dependable to users. However, the AR interface was found to reduce physical demand and task completion time, while increasing robot utilization. Furthermore, user's freedom of choice to collaborate with the robot may also affect the perceived usability of the system.

**Problem statement.** AR studies for robots had been limited to teleoperation and programming, but Industry 5.0 needs humans and robots working as a team in a shared physical workspace (composite manufacturing is the example).

**What they achieved.** Built a wearable AR head-mounted-display interface and tested it against a standard joystick interface in a user study (n=26). Users found AR more novel and the joystick more dependable, but AR reduced physical demand and task time and raised robot utilization. The paper ends with recommendations for AR-based human-robot teams.

**Relevance to this project.** A direct AR-versus-joystick comparison, useful as a user-study reference. (It is not a gamepad-jogging paper as an earlier note said.)

### 4. TeleopLab: Accessible and Intuitive Teleoperation of a Robotic Manipulator for Remote Labs

Ziling Chen, Yeo Jung Yoon, Rolando Bautista-Montesano, Zhen Zhao et al. - 2025 - [arXiv:2509.05547](https://arxiv.org/abs/2509.05547) - `research_papers/1_cobot_and_gamepad_teleoperation/2509.05547_teleoplab_accessible_and_intuitive_teleoperation_of_a_roboti.pdf`

**Abstract.** Teleoperation offers a promising solution for enabling hands-on learning in remote education, particularly in environments requiring interaction with real-world equipment. However, such remote experiences can be costly or non-intuitive. To address these challenges, we present TeleopLab, a mobile device teleoperation system that allows students to control a robotic arm and operate lab equipment. TeleopLab comprises a robotic arm, an adaptive gripper, cameras, lab equipment for a diverse range of applications, a user interface accessible through smartphones, and video call software. We conducted a user study, focusing on task performance, students' perspectives toward the system, usability, and workload assessment. Our results demonstrate a 46.1% reduction in task completion time as users gained familiarity with the system. Quantitative feedback highlighted improvements in students' perspectives after using the system, while NASA TLX and SUS assessments indicated a manageable workload of 38.2 and a positive usability of 73.8. TeleopLab successfully bridges the gap between physical labs and remote education, offering a scalable and effective platform for remote STEM learning.

**Problem statement.** Hands-on learning in remote education needs real equipment, but remote lab experiences are costly or non-intuitive.

**What they achieved.** TeleopLab: a robot arm with adaptive gripper, cameras and lab equipment, controlled from a smartphone interface plus video-call software. A user study showed a 46.1% drop in task completion time as users became familiar, a NASA-TLX workload of 38.2 and an SUS usability of 73.8.

**Relevance to this project.** An example of a phone as the only controller of an arm, with the usability instruments (NASA-TLX, SUS) one could reuse.

### 5. Mixed-Reality-Guided Teleoperation of a Collaborative Robot for Surgical Procedures

Gabriela Rus, Nadim Al Hajjar, Paul Tucan, Andra Ciocan et al. - 2024 - [arXiv:2402.12002](https://arxiv.org/abs/2402.12002) - `research_papers/1_cobot_and_gamepad_teleoperation/2402.12002_mixed_reality_guided_teleoperation_of_a_collaborative_robot_.pdf`

**Abstract.** The development of advanced surgical systems embedding the Master-Slave control strategy introduced the possibility of remote interaction between the surgeon and the patient, also known as teleoperation. The present paper aims to integrate innovative technologies into the teleoperation process to enhance workflow during surgeries. The proposed system incorporates a collaborative robot, Kuka IIWA LBR, and Hololens 2 (an augmented reality device), allowing the user to control the robot in an expansive environment that integrates actual (real data) with additional digital information imported via Hololens 2. Experimental data demonstrate the user's ability to control the Kuka IIWA using various gestures to position it with respect to real or digital objects. Thus, this system offers a novel solution to manipulate robots used in surgeries in a more intuitive manner, contributing to the reduction of the learning curve for surgeons. Calibration and testing in multiple scenarios demonstrate the efficiency of the system in providing seamless movements.

**Problem statement.** Surgical master-slave teleoperation could be made easier to learn and more informative by adding augmented information to the surgeon's view.

**What they achieved.** Combined a KUKA iiwa LBR cobot with a HoloLens 2, so the user positions the robot with gestures relative to real or digital objects. Calibration and tests in several scenarios are reported to give seamless movements, and the authors state it should shorten the surgeon's learning curve (the abstract gives no measured figure for that).

**Relevance to this project.** Gesture-based control of a cobot through a headset; related in spirit to the camera app's hand control.

### 6. Augmented Reality-Enhanced Robot Teleoperation for Collecting User Demonstrations

Shiqi Gong, Sebastian Zudaire, Chi Zhang, Zhen Li - 2025 - [arXiv:2509.11783](https://arxiv.org/abs/2509.11783) - `research_papers/1_cobot_and_gamepad_teleoperation/2509.11783_augmented_reality_enhanced_robot_teleoperation_for_collectin.pdf`

**Abstract.** Traditional industrial robot programming is often complex and time-consuming, typically requiring weeks or even months of effort from expert programmers. Although Programming by Demonstration (PbD) offers a more accessible alternative, intuitive interfaces for robot control and demonstration collection remain challenging. To address this, we propose an Augmented Reality (AR)-enhanced robot teleoperation system that integrates AR-based control with spatial point cloud rendering, enabling intuitive, contact-free demonstrations. This approach allows operators to control robots remotely without entering the workspace or using conventional tools like the teach pendant. The proposed system is generally applicable and has been demonstrated on ABB robot platforms, specifically validated with the IRB 1200 industrial robot and the GoFa 5 collaborative robot. A user study evaluates the impact of real-time environmental perception, specifically with and without point cloud rendering, on task completion accuracy, efficiency, and user confidence. Results indicate that enhanced perception significantly improves task performance by 28% and enhances user experience, as reflected by a 12% increase in the System Usability Scale (SUS) score. This work contributes to the advancement of intuitive robot teleoperation, AR interface design, environmental perception, and teleoperation safety mechanisms in industrial settings for demonstration collection. The collected demonstrations may serve as valuable training data for machine learning applications.

**Problem statement.** Programming industrial robots takes weeks or months of expert time, and programming-by-demonstration still lacks intuitive ways to control the robot and record demonstrations.

**What they achieved.** An AR teleoperation system with spatial point-cloud rendering that lets the operator demonstrate without entering the workspace or using the teach pendant. It was validated on an ABB IRB 1200 and a GoFa 5 cobot. In a user study, adding the point cloud improved task performance by 28% and raised the System Usability Scale score by 12%.

**Relevance to this project.** Industrial-cobot teleoperation that avoids the teach pendant, with a quantified benefit from better environment perception.

### 7. A Multipurpose Interface for Close- and Far-Proximity Control of Mobile Collaborative Robots

Hamidreza Raei, Juan M. Gandarias, Elena De Momi, Pietro Balatti et al. - 2024 - [arXiv:2406.02171](https://arxiv.org/abs/2406.02171) - `research_papers/1_cobot_and_gamepad_teleoperation/2406.02171_a_multipurpose_interface_for_close_and_far_proximity_control.pdf`

**Abstract.** This letter introduces an innovative visuo-haptic interface to control Mobile Collaborative Robots (MCR). Thanks to a passive detachable mechanism, the interface can be attached/detached from a robot, offering two control modes: local control (attached) and teleoperation (detached). These modes are integrated with a robot whole-body controller and presented in a unified close- and far-proximity control framework for MCR. The earlier introduction of the haptic component in this interface enabled users to execute intricate loco-manipulation tasks via admittance-type control, effectively decoupling task dynamics and enhancing human capabilities. In contrast, this ongoing work proposes a novel design that integrates a visual component. This design utilizes Visual-Inertial Odometry (VIO) for teleoperation, estimating the interface's pose through stereo cameras and an Inertial Measurement Unit (IMU). The estimated pose serves as the reference for the robot's end-effector in teleoperation mode. Hence, the interface offers complete flexibility and adaptability, enabling any user to operate an MCR seamlessly without needing expert knowledge. In this letter, we primarily focus on the new visual feature, and first present a performance evaluation of different VIO-based methods for teleoperation. Next, the interface's usability is analyzed in a home-care application and compared to an alternative designed by a commercial MoCap system. Results show comparable performance in terms of accuracy, completion time, and usability. Nevertheless, the proposed interface is low-cost, poses minimal wearability constraints, and can be used anywhere and anytime without needing external devices or additional equipment, offering a versatile and accessible solution for teleoperation.

**Problem statement.** Mobile collaborative robots need one interface for both close-range (local) and far-range (teleoperated) control, ideally without expensive motion-capture equipment.

**What they achieved.** A detachable visuo-haptic interface: attached it controls the robot locally, detached it is a teleoperation controller whose pose comes from visual-inertial odometry (stereo cameras plus IMU). In a home-care task it matched an Xsens motion-capture system in workload and slightly beat it on quantitative measures, while being low-cost and needing no external sensors.

**Relevance to this project.** Evidence that a pose-only handheld controller can match motion capture for commanding a robot end effector.

### 8. Online Recognition of Incomplete Gesture Data to Interface Collaborative Robots

M. A. Simão, O. Gibaru, P. Neto - 2023 - [arXiv:2304.06777](https://arxiv.org/abs/2304.06777) - `research_papers/1_cobot_and_gamepad_teleoperation/2304.06777_online_recognition_of_incomplete_gesture_data_to_interface_c.pdf`

**Abstract.** Online recognition of gestures is critical for intuitive human-robot interaction (HRI) and further push collaborative robotics into the market, making robots accessible to more people. The problem is that it is difficult to achieve accurate gesture recognition in real unstructured environments, often using distorted and incomplete multisensory data. This paper introduces an HRI framework to classify large vocabularies of interwoven static gestures (SGs) and dynamic gestures (DGs) captured with wearable sensors. DG features are obtained by applying data dimensionality reduction to raw data from sensors (resampling with cubic interpolation and principal component analysis). Experimental tests were conducted using the UC2017 hand gesture dataset with samples from eight different subjects. The classification models show an accuracy of 95.6% for a library of 24 SGs with a random forest and 99.3% for 10 DGs using artificial neural networks. These results compare equally or favorably with different commonly used classifiers. Long short-term memory deep networks achieved similar performance in online frame-by-frame classification using raw incomplete data, performing better in terms of accuracy than static models with specially crafted features, but worse in training and inference time. The recognized gestures are used to teleoperate a robot in a collaborative process that consists in preparing a breakfast meal.

**Problem statement.** Gesture recognition for human-robot interaction is hard in unstructured environments because sensor data is distorted and incomplete, and vocabularies of static and dynamic gestures are large.

**What they achieved.** A framework that classifies static and dynamic gestures from wearable sensors (resampling plus PCA features). On the UC2017 dataset it reached 95.6% for 24 static gestures (random forest) and 99.3% for 10 dynamic gestures (neural network). LSTMs work frame by frame on raw incomplete data, and dynamic gestures can be recognised early, since accuracy with 50-75% of the frames was higher than with the full sample. The gestures teleoperated a robot through a breakfast-preparation task.

**Relevance to this project.** Relevant to the camera app's gripper gestures (fist / open palm): shows recognition can run before a gesture is finished.

### 9. TELESIM: A Modular and Plug-and-Play Framework for Robotic Arm Teleoperation using a Digital Twin

Florent P Audonnet, Jonathan Grizou, Andrew Hamilton, Gerardo Aragon-Camarasa - 2023 - [arXiv:2309.10579](https://arxiv.org/abs/2309.10579) - `research_papers/1_cobot_and_gamepad_teleoperation/2309.10579_telesim_a_modular_and_plug_and_play_framework_for_robotic_ar.pdf`

**Abstract.** We present TELESIM, a modular and plug-and-play framework for direct teleoperation of a robotic arm using a digital twin as the interface between the user and the robotic system. We tested TELESIM by performing a user survey with 37 participants on two different robots using two different control modalities: a virtual reality controller and a finger mapping hardware controller using different grasping systems. Users were asked to teleoperate the robot to pick and place 3 cubes in a tower and to repeat this task as many times as possible in 10 minutes, with only 5 minutes of training beforehand. Our experimental results show that most users were able to succeed by building at least a tower of 3 cubes regardless of the control modality or robot used, demonstrating the user-friendliness of TELESIM.

**Problem statement.** Robot teleoperation is hard for non-experts, and there was little evaluation of non-expert teleoperation for ordinary pick-and-place tasks.

**What they achieved.** TELESIM, a modular plug-and-play framework that uses a digital twin as the interface. With 37 participants, two robots and two control modalities (VR controller and finger-mapping controller), most users built at least one three-cube tower within 10 minutes after only 5 minutes of training. Code is on GitHub.

**Relevance to this project.** A baseline for direct teleoperation and a template for how to run a short non-expert user study.

### 10. IMMERTWIN: A Mixed Reality Framework for Enhanced Robotic Arm Teleoperation

Florent P. Audonnet, Ixchel G. Ramirez-Alpizar, Gerardo Aragon-Camarasa - 2024 - [arXiv:2409.08964](https://arxiv.org/abs/2409.08964) - `research_papers/1_cobot_and_gamepad_teleoperation/2409.08964_immertwin_a_mixed_reality_framework_for_enhanced_robotic_arm.pdf`

**Abstract.** We present IMMERTWIN, a mixed reality framework for enhance robotic arm teleoperation using a closed-loop digital twin as a bridge for interaction between the user and the robotic system. We evaluated IMMERTWIN by performing a medium-scale user survey with 26 participants on two robots. Users were asked to teleoperate with both robots inside the virtual environment to pick and place 3 cubes in a tower and to repeat this task as many times as possible in 10 minutes, with only 5 minutes of training beforehand. Our experimental results show that most users were able to succeed by building at least a tower of 3 cubes regardless of the robot used and a maximum of 10 towers (1 tower per minute). In addition, users preferred to use IMMERTWIN over our previous work, TELESIM, as it caused them less mental workload. The project website and source code can be found at: https://cvas-ug.github.io/immertwin

**Problem statement.** Direct teleoperation without a good view of the robot's situation places a heavy mental load on the operator (follow-up to TELESIM).

**What they achieved.** IMMERTWIN puts the digital twin in a mixed-reality headset. With 26 participants on two robots, most built a tower of at least three cubes, with a best of 10 towers (one per minute). Users who had also tried TELESIM preferred IMMERTWIN because it was less mentally demanding, although the objective teleoperation metrics did not improve significantly.

**Relevance to this project.** Shows that a better interface can lower workload without changing raw speed or accuracy.

### 11. Teleoperation of Humanoid Robots: A Survey

Kourosh Darvish, Luigi Penco, Joao Ramos, Rafael Cisneros et al. - 2023 - [arXiv:2301.04317](https://arxiv.org/abs/2301.04317) - `research_papers/1_cobot_and_gamepad_teleoperation/2301.04317_teleoperation_of_humanoid_robots_a_survey.pdf`

**Abstract.** Teleoperation of humanoid robots enables the integration of the cognitive skills and domain expertise of humans with the physical capabilities of humanoid robots. The operational versatility of humanoid robots makes them the ideal platform for a wide range of applications when teleoperating in a remote environment. However, the complexity of humanoid robots imposes challenges for teleoperation, particularly in unstructured dynamic environments with limited communication. Many advancements have been achieved in the last decades in this area, but a comprehensive overview is still missing. This survey paper gives an extensive overview of humanoid robot teleoperation, presenting the general architecture of a teleoperation system and analyzing the different components. We also discuss different aspects of the topic, including technological and methodological advances, as well as potential applications. A web-based version of the paper can be found at https://humanoid-teleoperation.github.io/.

**Problem statement.** Teleoperating humanoids is hard in unstructured environments with limited communication, and no comprehensive overview of the field existed.

**What they achieved.** A survey that lays out the general architecture of a humanoid teleoperation system, analyses each component, and covers technological and methodological advances and applications. A web version is provided.

**Relevance to this project.** Background reading on teleoperation system architecture (interfaces, control, feedback). The conclusion was not captured by my text extraction, so this entry rests on the abstract.


---

## Vision hand tracking

### 12. MediaPipe Hands: On-device Real-time Hand Tracking

Fan Zhang, Valentin Bazarevsky, Andrey Vakunov, Andrei Tkachenka et al. - 2020 - [arXiv:2006.10214](https://arxiv.org/abs/2006.10214) - `research_papers/2_vision_hand_tracking/2006.10214_mediapipe_hands_on_device_real_time_hand_tracking.pdf`

**Abstract.** We present a real-time on-device hand tracking pipeline that predicts hand skeleton from single RGB camera for AR/VR applications. The pipeline consists of two models: 1) a palm detector, 2) a hand landmark model. It's implemented via MediaPipe, a framework for building cross-platform ML solutions. The proposed model and pipeline architecture demonstrates real-time inference speed on mobile GPUs and high prediction quality. MediaPipe Hands is open sourced at https://mediapipe.dev.

**Problem statement.** Hand tracking for AR/VR usually needed depth sensors or models too heavy for commodity mobile devices.

**What they achieved.** MediaPipe Hands: a two-model pipeline (a palm detector and a hand-landmark model) that predicts the hand skeleton, as 2.5D landmarks, from a single RGB camera. It runs in real time on mobile GPUs and is open source.

**Relevance to this project.** This is the hand-landmark model the camera app uses to follow the index finger and wrist.

### 13. DexPilot: Vision Based Teleoperation of Dexterous Robotic Hand-Arm System

Ankur Handa, Karl Van Wyk, Wei Yang, Jacky Liang et al. - 2019 - [arXiv:1910.03135](https://arxiv.org/abs/1910.03135) - `research_papers/2_vision_hand_tracking/1910.03135_dexpilot_vision_based_teleoperation_of_dexterous_robotic_han.pdf`

**Abstract.** Teleoperation offers the possibility of imparting robotic systems with sophisticated reasoning skills, intuition, and creativity to perform tasks. However, current teleoperation solutions for high degree-of-actuation (DoA), multi-fingered robots are generally cost-prohibitive, while low-cost offerings usually provide reduced degrees of control. Herein, a low-cost, vision based teleoperation system, DexPilot, was developed that allows for complete control over the full 23 DoA robotic system by merely observing the bare human hand. DexPilot enables operators to carry out a variety of complex manipulation tasks that go beyond simple pick-and-place operations. This allows for collection of high dimensional, multi-modality, state-action data that can be leveraged in the future to learn sensorimotor policies for challenging manipulation tasks. The system performance was measured through speed and reliability metrics across two human demonstrators on a variety of tasks. The videos of the experiments can be found at https://sites.google.com/view/dex-pilot.

**Problem statement.** Teleoperating high-degree-of-actuation multi-fingered hand-arm systems is either cost-prohibitive, or the cheap options give reduced control.

**What they achieved.** DexPilot, a low-cost vision-based system that gives complete control of a 23-DoA hand-arm robot just by observing the operator's bare hand. It handles complex manipulation beyond pick-and-place, and records high-dimensional state-action data for later policy learning. Performance was measured by speed and reliability across two demonstrators.

**Relevance to this project.** An early example of bare-hand camera teleoperation. The conclusion text was not captured by my extraction, so this entry rests on the abstract.

### 14. AnyTeleop: A General Vision-Based Dexterous Robot Arm-Hand Teleoperation System

Yuzhe Qin, Wei Yang, Binghao Huang, Karl Van Wyk et al. - 2023 - [arXiv:2307.04577](https://arxiv.org/abs/2307.04577) - `research_papers/2_vision_hand_tracking/2307.04577_anyteleop_a_general_vision_based_dexterous_robot_arm_hand_te.pdf`

**Abstract.** Vision-based teleoperation offers the possibility to endow robots with human-level intelligence to physically interact with the environment, while only requiring low-cost camera sensors. However, current vision-based teleoperation systems are designed and engineered towards a particular robot model and deploy environment, which scales poorly as the pool of the robot models expands and the variety of the operating environment increases. In this paper, we propose AnyTeleop, a unified and general teleoperation system to support multiple different arms, hands, realities, and camera configurations within a single system. Although being designed to provide great flexibility to the choice of simulators and real hardware, our system can still achieve great performance. For real-world experiments, AnyTeleop can outperform a previous system that was designed for a specific robot hardware with a higher success rate, using the same robot. For teleoperation in simulation, AnyTeleop leads to better imitation learning performance, compared with a previous system that is particularly designed for that simulator. Project page: https://yzqin.github.io/anyteleop/.

**Problem statement.** Vision-based teleoperation systems are built for one robot model and one environment, so they scale poorly.

**What they achieved.** AnyTeleop: one system supporting many arms, hands, simulated or real settings and camera setups. It beat a hardware-specific system with a higher success rate on the same real robot, and gave better imitation-learning results in simulation than a simulator-specific system. It is open source.

**Relevance to this project.** A design reference for a hardware-agnostic vision teleoperation layer, which is how this project split its apps from the shared core.

### 15. From One Hand to Multiple Hands: Imitation Learning for Dexterous Manipulation from Single-Camera Teleoperation

Yuzhe Qin, Hao Su, Xiaolong Wang - 2022 - [arXiv:2204.12490](https://arxiv.org/abs/2204.12490) - `research_papers/2_vision_hand_tracking/2204.12490_from_one_hand_to_multiple_hands_imitation_learning_for_dexte.pdf`

**Abstract.** We propose to perform imitation learning for dexterous manipulation with multi-finger robot hand from human demonstrations, and transfer the policy to the real robot hand. We introduce a novel single-camera teleoperation system to collect the 3D demonstrations efficiently with only an iPad and a computer. One key contribution of our system is that we construct a customized robot hand for each user in the physical simulator, which is a manipulator resembling the same kinematics structure and shape of the operator's hand. This provides an intuitive interface and avoid unstable human-robot hand retargeting for data collection, leading to large-scale and high quality data. Once the data is collected, the customized robot hand trajectories can be converted to different specified robot hands (models that are manufactured) to generate training demonstrations. With imitation learning using our data, we show large improvement over baselines with multiple complex manipulation tasks. Importantly, we show our learned policy is significantly more robust when transferring to the real robot. More videos can be found in the https://yzqin.github.io/dex-teleop-imitation .

**Problem statement.** Learning dexterous manipulation from human demonstrations needs good 3D hand data, and mapping a human hand to a robot hand (retargeting) is unstable.

**What they achieved.** A single-camera teleoperation system (an iPad and a computer) that builds a customized robot hand per user in the physics simulator, matching the operator's hand structure, so no unstable retargeting is needed during collection. The data can then be converted to different real robot hands. Imitation learning on it improved strongly over baselines and the learned policy transferred more robustly to the real robot.

**Relevance to this project.** Single-camera hand tracking as a data-collection tool, close in setup to the camera app.

### 16. A Vision-Based Shared-Control Teleoperation Scheme for Controlling the Robotic Arm of a Four-Legged Robot

Murilo Vinicius da Silva, Matheus Hipolito Carvalho, Juliano Negri, Thiago Segreto et al. - 2025 - [arXiv:2508.14994](https://arxiv.org/abs/2508.14994) - `research_papers/2_vision_hand_tracking/2508.14994_a_vision_based_shared_control_teleoperation_scheme_for_contr.pdf`

**Abstract.** In hazardous and remote environments, robotic systems perform critical tasks demanding improved safety and efficiency. Among these, quadruped robots with manipulator arms offer mobility and versatility for complex operations. However, teleoperating quadruped robots is challenging due to the lack of integrated obstacle detection and intuitive control methods for the robotic arm, increasing collision risks in confined or dynamically changing workspaces. Teleoperation via joysticks or pads can be non-intuitive and demands a high level of expertise due to its complexity, culminating in a high cognitive load on the operator. To address this challenge, a teleoperation approach that directly maps human arm movements to the robotic manipulator offers a simpler and more accessible solution. This work proposes an intuitive remote control by leveraging a vision-based pose estimation pipeline that utilizes an external camera with a machine learning-based model to detect the operator's wrist position. The system maps these wrist movements into robotic arm commands to control the robot's arm in real-time. A trajectory planner ensures safe teleoperation by detecting and preventing collisions with both obstacles and the robotic arm itself. The system was validated on the real robot, demonstrating robust performance in real-time control. This teleoperation approach provides a cost-effective solution for industrial applications where safety, precision, and ease of use are paramount, ensuring reliable and intuitive robotic control in high-risk environments.

**Problem statement.** Teleoperating the arm of a quadruped robot with a joystick is non-intuitive, demands expertise, loads the operator, and lacks obstacle detection.

**What they achieved.** An external camera plus a machine-learning model tracks the operator's wrist position (and hand pose for orientation) and maps it to arm commands in real time. A trajectory planner detects collisions with obstacles and with the arm itself; the conclusion lists obstacle-avoiding path planning as future work. Two users completed pick-and-place on the real robot.

**Relevance to this project.** The closest match to the camera app: wrist position and hand orientation from a camera drive an arm, with collision checks.

### 17. Open TeleDex: A Hardware-Agnostic Teleoperation System for Imitation Learning based Dexterous Manipulation

Xu Chi, Chao Zhang, Yang Su, Lingfeng Dou et al. - 2025 - [arXiv:2510.14771](https://arxiv.org/abs/2510.14771) - `research_papers/2_vision_hand_tracking/2510.14771_open_teledex_a_hardware_agnostic_teleoperation_system_for_im.pdf`

**Abstract.** Accurate and high-fidelity demonstration data acquisition is a critical bottleneck for deploying robot Imitation Learning (IL) systems, particularly when dealing with heterogeneous robotic platforms. Existing teleoperation systems often fail to guarantee high-precision data collection across diverse types of teleoperation devices. To address this, we developed Open TeleDex, a unified teleoperation framework engineered for demonstration data collection. Open TeleDex specifically tackles the TripleAny challenge, seamlessly supporting any robotic arm, any dexterous hand, and any external input device. Furthermore, we propose a novel hand pose retargeting algorithm that significantly boosts the interoperability of Open TeleDex, enabling robust and accurate compatibility with an even wider spectrum of heterogeneous master and slave equipment. Open TeleDex establishes a foundational, high-quality, and publicly available platform for accelerating both academic research and industry development in complex robotic manipulation and IL.

**Problem statement.** Collecting accurate demonstration data across different robot arms, dexterous hands and input devices is a bottleneck for imitation learning.

**What they achieved.** Open TeleDex: a unified framework that supports any arm, any dexterous hand and any input device ('TripleAny'), with a hardware abstraction layer, a new hand-pose retargeting algorithm and an end-to-end multi-modal data pipeline. Its data synchronization success rate stayed above 99%.

**Relevance to this project.** Another hardware-agnostic layering example, with data-synchronization numbers.

### 18. TeleDex: Accessible Dexterous Teleoperation

Omar Rayyan, Maximilian Gilles, Yuchen Cui - 2026 - [arXiv:2603.17065](https://arxiv.org/abs/2603.17065) - `research_papers/2_vision_hand_tracking/2603.17065_teledex_accessible_dexterous_teleoperation.pdf`

**Abstract.** Despite increasing dataset scale and model capacity, robot manipulation policies still struggle to generalize beyond their training distributions. As a result, deploying state-of-the-art policies in new environments, tasks, or robot embodiments often requires collecting additional demonstrations. Enabling this in real-world deployment settings requires tools that allow users to collect demonstrations quickly, affordably, and with minimal setup. We present TeleDex, an open-source system for intuitive teleoperation of dexterous hands and robotic manipulators using any readily available phone. The system streams low-latency 6-DoF wrist poses and articulated 21-DoF hand state estimates from the phone, which are retargeted to robot arms and multi-fingered hands without requiring external tracking infrastructure. TeleDex supports both a handheld phone-only mode and an optional 3D-printable hand-mounted interface for finger-level teleoperation. By lowering the hardware and setup barriers to dexterous teleoperation, TeleDex enables users to quickly collect demonstrations during deployment to support policy fine-tuning. We evaluate the system across simulation and real-world manipulation tasks, demonstrating its effectiveness as a unified scalable interface for robot teleoperation. All software and hardware designs, along with demonstration videos, are open-source and available at orayyan.com/teledex.

**Problem statement.** Robot policies still need new demonstrations when deployed in new places or on new robots, and collecting them needs to be quick, cheap and low-setup.

**What they achieved.** TeleDex: an open-source system that streams 6-DoF wrist pose and 21-DoF hand state from an ordinary phone and retargets it to arms and multi-finger hands without external tracking. It has a handheld phone-only mode and an optional 3D-printable hand mount. It was tested in simulation and on several real robots, and the collected demonstrations were good enough for downstream policy learning.

**Relevance to this project.** Phone-as-controller, the same idea as Phone2Act.

### 19. ViHaTeleop: A Low-Cost, Lightweight Visual-Haptic Teleoperation System for Dexterous Manipulation Learning

Fucai Zhu, Yanhou Lai, Paul Maestre, Koichi Hashimoto - 2026 - [arXiv:2608.16572](https://arxiv.org/abs/2608.16572) - `research_papers/2_vision_hand_tracking/2608.16572_vihateleop_a_low_cost_lightweight_visual_haptic_teleoperatio.pdf`

**Abstract.** Learning from demonstration is a promising approach for dexterous manipulation, but collecting high-quality contact-critical demonstrations remains difficult with low-cost teleoperation hardware. We present ViHaTeleop, a lightweight (0.7 kg), low-cost (\$550) visual-haptic teleoperation system with SLAM-based wrist tracking, camera-based hand tracking, and finger-wise vibrotactile feedback through Linear Resonant Actuators (LRA). The system includes several design choices (LED illumination, fisheye hand camera, and tactile-aware retargeting constraints) and is deployed on Franka + LEAP Hand + 9DTact in both real and simulated environments. Under matched with/without-haptic conditions with nine participants across six contact-critical tasks, haptics improved success rates across all tasks (+2.2 to +15.6 percentage points), while completion-time effects were task-dependent. Subjective ratings showed significant gains in contact clarity and grasp confidence in both simulation and real-world settings (Wilcoxon signed-rank, $p<0.05$). We also integrate a lightweight depth-camera-based tactile proxy in Isaac Sim, enabling a full pipeline from multi-modal demonstration collection to visual-tactile policy training. Preliminary downstream validation by training visual-tactile policies from collected demonstrations shows tactile cues benefit contact-critical subtasks (peg-in-hole: +17 percentage points over vision-only).

**Problem statement.** Low-cost teleoperation systems have no haptic feedback, but contact-critical tasks need it for operator awareness.

**What they achieved.** ViHaTeleop: a 0.7 kg, $550 system with SLAM wrist tracking, camera hand tracking and vibrotactile feedback to each finger, deployed on Franka + LEAP Hand + 9DTact. With nine participants on six tasks, haptics raised success on every task (+2.2 to +15.6 points); completion time effects varied. Preliminary policy training showed tactile cues helped (peg-in-hole +17 points over vision-only).

**Relevance to this project.** Evidence for the value of feedback to the operator, which this project does not yet have (the gripper readout shows only the last command).


---

## Smartphone and wearable teleoperation

### 20. Phone2Act: A Low-Cost, Hardware-Agnostic Teleoperation System for Scalable VLA Data Collection

Om Mandhane, Bipin Yadav, Sangeetha Prasanna Ram, Gopalakrishnan Narayanan - 2026 - [arXiv:2605.01948](https://arxiv.org/abs/2605.01948) - `research_papers/3_smartphone_and_wearable_teleoperation/2605.01948_phone2act_a_low_cost_hardware_agnostic_teleoperation_system_.pdf`

**Abstract.** Collecting diverse, high-quality manipulation data for Vision-Language-Action (VLA) model training remains prohibitively expensive for many research groups, as existing teleoperation frameworks rely on specialized hardware or are tightly coupled to specific robot platforms. We present Phone2Act, a low-cost, hardware-agnostic teleoperation framework that transforms a commodity smartphone into a 6-DoF robot controller via Google ARCore. Built on a modular ROS 2 architecture, Phone2Act decouples control logic from hardware specifics through interchangeable bridge nodes, supporting platforms from industrial cobots to low-cost bimanual arms without code modification. A Universal Recorder synchronizes multi-camera RGB streams with robot state feedback and exports demonstrations natively in the LeRobot dataset format, eliminating post-processing and enabling immediate VLA fine-tuning. We validate the framework by fine-tuning GR00T-N1.5 on 130 collected episodes, achieving a 90% success rate on a real-world multi-stage pick-and-place task deployed on a physical Dobot CR5.

**Problem statement.** Collecting data to train vision-language-action (VLA) models is too expensive for many labs, because teleoperation frameworks need specialised hardware or are tied to one robot.

**What they achieved.** Phone2Act: a smartphone becomes a 6-DoF controller through Google ARCore, on a modular ROS 2 design with interchangeable bridge nodes for different robots. A Universal Recorder synchronizes multi-camera video with robot state and exports LeRobot-format datasets. Fine-tuning GR00T-N1.5 on 130 collected episodes gave a 90% success rate on a multi-stage pick-and-place on a real Dobot CR5. Future work: haptic feedback through the phone's vibration motor.

**Relevance to this project.** The project this software started from, on the same robot (Dobot CR5); its gripper approach (Modbus frame via the controller's HTTP interface) is the one used here.

### 21. COBALT: Crowdsourcing Robot Learning via Cloud-Based Teleoperation with Smartphones

Ayush Agarwal, Ansh Gandhi, Jeremy A. Collins, Omar Rayyan et al. - 2026 - [arXiv:2605.19138](https://arxiv.org/abs/2605.19138) - `research_papers/3_smartphone_and_wearable_teleoperation/2605.19138_cobalt_crowdsourcing_robot_learning_via_cloud_based_teleoper.pdf`

**Abstract.** The scarcity of large-scale, high-quality demonstration data remains a bottleneck in scaling imitation learning for robotic manipulation. We present COBALT, a teleoperation platform designed to democratize robot learning at scale both in simulation and in the real world. By leveraging vectorized environments, our scalable, load-balanced infrastructure supports concurrent teleoperation by multiple users on a single GPU, yielding a significant reduction in teleoperation cost. Operators can connect from nearly anywhere on Earth using commonly available devices, including single or dual smartphones, VR headsets, 3D mice, and keyboards. An inmemory data cache and efficient video streaming keep control and rendering synchronous, sustaining dozens of concurrent users at 20 Hz with sub-100 ms end-to-end latency for up to 8 concurrent users per GPU. We also demonstrate stable operation supporting 256 simulated clients across 8 GPUs, underscoring the system's ability to scale across hardware and within individual servers. We perform a comprehensive user study showing that phone-based teleoperation performs comparably to or better than specialized hardware, enabling faster, more ergonomic data collection. To ensure data quality, COBALT logs a suite of real-time metrics to automatically filter suboptimal demonstrations. We further demonstrate that a structured user training curriculum significantly improves data collection quality. Guided by insights from our user study, we crowdsource the collection of a large-scale, high-quality pilot dataset with 7500+ demonstrations (50+ hours) collected with smartphones across nine countries over five days. We validate the dataset's quality by training state-of-the-art imitation learning algorithms. Please visit https://cobalt-teleop.github.io/ for more details.

**Problem statement.** Large, high-quality demonstration datasets are scarce, partly because teleoperation needs a human per robot or simulator.

**What they achieved.** COBALT: a cloud teleoperation platform where operators connect with phones, VR headsets, 3D mice or keyboards. It sustains 20 Hz with under 100 ms end-to-end latency for up to 8 concurrent users per GPU, and ran 256 simulated clients over 8 GPUs. A user study found phone teleoperation comparable to or better than specialised hardware. It crowdsourced 7,500+ demonstrations (50+ hours) from nine countries in five days and validated them by training imitation-learning algorithms.

**Relevance to this project.** Evidence that phones are competitive controllers, and a source of data-quality metrics and operator training ideas.

### 22. iRoCo: Intuitive Robot Control From Anywhere Using a Smartwatch

Fabian C Weigend, Xiao Liu, Shubham Sonawani, Neelesh Kumar et al. - 2024 - [arXiv:2403.07199](https://arxiv.org/abs/2403.07199) - `research_papers/3_smartphone_and_wearable_teleoperation/2403.07199_iroco_intuitive_robot_control_from_anywhere_using_a_smartwat.pdf`

**Abstract.** This paper introduces iRoCo (intuitive Robot Control) - a framework for ubiquitous human-robot collaboration using a single smartwatch and smartphone. By integrating probabilistic differentiable filters, iRoCo optimizes a combination of precise robot control and unrestricted user movement from ubiquitous devices. We demonstrate and evaluate the effectiveness of iRoCo in practical teleoperation and drone piloting applications. Comparative analysis shows no significant difference between task performance with iRoCo and gold-standard control systems in teleoperation tasks. Additionally, iRoCo users complete drone piloting tasks 32\% faster than with a traditional remote control and report less frustration in a subjective load index questionnaire. Our findings strongly suggest that iRoCo is a promising new approach for intuitive robot control through smartwatches and smartphones from anywhere, at any time. The code is available at www.github.com/wearable-motion-capture

**Problem statement.** Motion capture is costly, stationary and needs calibration; IMU suits still need careful placement.

**What they achieved.** iRoCo: robot control with one smartwatch and one smartphone, using differentiable ensemble Kalman filters to balance tracking accuracy and unrestricted user movement. Teleoperation performance showed no significant difference from gold-standard systems, and drone piloting tasks were 32% faster than with a traditional remote with less frustration.

**Relevance to this project.** Another wearable-controller option, relevant to a possible future non-camera hand input.

### 23. Low-Cost Teleoperation Extension for Mobile Manipulators

Danil Belov, Artem Erkhov, Yaroslav Savotin, Tatiana Podladchikova et al. - 2026 - [arXiv:2603.07672](https://arxiv.org/abs/2603.07672) - `research_papers/3_smartphone_and_wearable_teleoperation/2603.07672_low_cost_teleoperation_extension_for_mobile_manipulators.pdf`

**Abstract.** Teleoperation of mobile bimanual manipulators requires simultaneous control of high-dimensional systems, often necessitating expensive specialized equipment. We present an open-source teleoperation framework that enables intuitive whole body control using readily available commodity hardware. Our system combines smartphone-based head tracking for camera control, leader arms for bilateral manipulation, and foot pedals for hands-free base navigation. Using a standard smartphone with IMU and display, we eliminate the need for costly VR helmets while maintaining immersive visual feedback. The modular architecture integrates seamlessly with the XLeRobot framework, but can be easily adapted to other types of mobile manipulators. We validate our approach through user studies that demonstrate improved task performance and reduced cognitive load compared to keyboard-based control.

**Problem statement.** Mobile bimanual manipulators are high-dimensional, and VR/mocap control is expensive while keyboard control is clumsy.

**What they achieved.** An open-source framework with phone-based head tracking for the camera, leader arms for the arms, and foot pedals for base motion, built on LeRobot and XLeRobot. User studies showed better task performance and lower cognitive load than keyboard control.

**Relevance to this project.** A low-cost multi-input design; the phone's IMU replaces a VR headset.


---

## Leader follower and vr

### 24. GELLO: A General, Low-Cost, and Intuitive Teleoperation Framework for Robot Manipulators

Philipp Wu, Yide Shentu, Zhongke Yi, Xingyu Lin et al. - 2023 - [arXiv:2309.13037](https://arxiv.org/abs/2309.13037) - `research_papers/4_leader_follower_and_VR/2309.13037_gello_a_general_low_cost_and_intuitive_teleoperation_framewo.pdf`

**Abstract.** Humans can teleoperate robots to accomplish complex manipulation tasks. Imitation learning has emerged as a powerful framework that leverages human teleoperated demonstrations to teach robots new skills. However, the performance of the learned policies is bottlenecked by the quality, scale, and variety of the demonstration data. In this paper, we aim to lower the barrier to collecting large and high-quality human demonstration data by proposing a GEneraL framework for building LOw-cost and intuitive teleoperation systems for robotic manipulation (GELLO). Given a target robot arm, we build a GELLO controller device that has the same kinematic structure as the target arm, leveraging 3D-printed parts and economical off-the-shelf motors. GELLO is easy to build and intuitive to use. Through an extensive user study, we show that GELLO enables more reliable and efficient demonstration collection compared to other cost efficient teleoperation devices commonly used in the imitation learning literature such as virtual reality controllers and 3D spacemouses. We further demonstrate the capabilities of GELLO for performing complex bi-manual and contact-rich manipulation tasks. To make GELLO accessible to everyone, we have designed and built GELLO systems for 3 commonly used robotic arms: Franka, UR5, and xArm. All software and hardware are open-sourced and can be found on our website: https://wuphilipp.github.io/gello/.

**Problem statement.** Imitation learning is limited by the quality, scale and variety of human demonstrations; VR controllers and 3D mice are cheap but unreliable for complex tasks.

**What they achieved.** GELLO: a 3D-printed leader device with the same kinematic structure as the target arm, driven by cheap off-the-shelf motors. A large user study showed more reliable and efficient demonstration collection than VR controllers and 3D SpaceMice. It also did bimanual and contact-rich tasks, and was built for Franka, UR5 and xArm; everything is open source.

**Relevance to this project.** The reference point for leader-follower teleoperation against which gamepad/camera input is compared.

### 25. Learning Fine-Grained Bimanual Manipulation with Low-Cost Hardware

Tony Z. Zhao, Vikash Kumar, Sergey Levine, Chelsea Finn - 2023 - [arXiv:2304.13705](https://arxiv.org/abs/2304.13705) - `research_papers/4_leader_follower_and_VR/2304.13705_learning_fine_grained_bimanual_manipulation_with_low_cost_ha.pdf`

**Abstract.** Fine manipulation tasks, such as threading cable ties or slotting a battery, are notoriously difficult for robots because they require precision, careful coordination of contact forces, and closed-loop visual feedback. Performing these tasks typically requires high-end robots, accurate sensors, or careful calibration, which can be expensive and difficult to set up. Can learning enable low-cost and imprecise hardware to perform these fine manipulation tasks? We present a low-cost system that performs end-to-end imitation learning directly from real demonstrations, collected with a custom teleoperation interface. Imitation learning, however, presents its own challenges, particularly in high-precision domains: errors in the policy can compound over time, and human demonstrations can be non-stationary. To address these challenges, we develop a simple yet novel algorithm, Action Chunking with Transformers (ACT), which learns a generative model over action sequences. ACT allows the robot to learn 6 difficult tasks in the real world, such as opening a translucent condiment cup and slotting a battery with 80-90% success, with only 10 minutes worth of demonstrations. Project website: https://tonyzhaozh.github.io/aloha/

**Problem statement.** Fine manipulation (cable ties, slotting a battery) normally needs expensive, calibrated hardware, and imitation learning suffers from compounding errors.

**What they achieved.** ALOHA, a low-cost teleoperation interface, plus Action Chunking with Transformers (ACT), which predicts sequences of actions. Six real-world tasks, such as opening a condiment cup and slotting a battery, reached 80-90% success from about 10 minutes of demonstrations. The authors note tasks like buttoning a shirt remain out of reach.

**Relevance to this project.** The paper that popularised low-cost leader-follower data collection.

### 26. ALOHA 2: An Enhanced Low-Cost Hardware for Bimanual Teleoperation

 ALOHA 2 Team, Jorge Aldaco, Travis Armstrong, Robert Baruch et al. - 2024 - [arXiv:2405.02292](https://arxiv.org/abs/2405.02292) - `research_papers/4_leader_follower_and_VR/2405.02292_aloha_2_an_enhanced_low_cost_hardware_for_bimanual_teleopera.pdf`

**Abstract.** Diverse demonstration datasets have powered significant advances in robot learning, but the dexterity and scale of such data can be limited by the hardware cost, the hardware robustness, and the ease of teleoperation. We introduce ALOHA 2, an enhanced version of ALOHA that has greater performance, ergonomics, and robustness compared to the original design. To accelerate research in large-scale bimanual manipulation, we open source all hardware designs of ALOHA 2 with a detailed tutorial, together with a MuJoCo model of ALOHA 2 with system identification. See the project website at aloha-2.github.io.

**Problem statement.** Data scale and dexterity are limited by hardware cost, robustness and ease of teleoperation of the original ALOHA.

**What they achieved.** ALOHA 2: improved grippers, gravity compensation, frame and cameras, with all hardware designs and a tutorial open-sourced, plus a MuJoCo model with system identification. The paper is a hardware description and reports no benchmark numbers in the abstract.

**Relevance to this project.** Hardware-design reference for leader-follower systems.

### 27. Mobile ALOHA: Learning Bimanual Mobile Manipulation with Low-Cost Whole-Body Teleoperation

Zipeng Fu, Tony Z. Zhao, Chelsea Finn - 2024 - [arXiv:2401.02117](https://arxiv.org/abs/2401.02117) - `research_papers/4_leader_follower_and_VR/2401.02117_mobile_aloha_learning_bimanual_mobile_manipulation_with_low_.pdf`

**Abstract.** Imitation learning from human demonstrations has shown impressive performance in robotics. However, most results focus on table-top manipulation, lacking the mobility and dexterity necessary for generally useful tasks. In this work, we develop a system for imitating mobile manipulation tasks that are bimanual and require whole-body control. We first present Mobile ALOHA, a low-cost and whole-body teleoperation system for data collection. It augments the ALOHA system with a mobile base, and a whole-body teleoperation interface. Using data collected with Mobile ALOHA, we then perform supervised behavior cloning and find that co-training with existing static ALOHA datasets boosts performance on mobile manipulation tasks. With 50 demonstrations for each task, co-training can increase success rates by up to 90%, allowing Mobile ALOHA to autonomously complete complex mobile manipulation tasks such as sauteing and serving a piece of shrimp, opening a two-door wall cabinet to store heavy cooking pots, calling and entering an elevator, and lightly rinsing a used pan using a kitchen faucet. Project website: https://mobile-aloha.github.io

**Problem statement.** Most imitation learning is table-top, lacking the mobility and dexterity of useful tasks.

**What they achieved.** Mobile ALOHA adds a mobile base and whole-body teleoperation. Co-training behaviour cloning with static ALOHA data raised success by up to 90% with 50 demonstrations per task, and the robot completed tasks like sauteing shrimp, using a cabinet and calling an elevator. The system cost under $32k and is open source.

**Relevance to this project.** Shows how much co-training with existing data helps when only a few demonstrations are collected.

### 28. U-ARM : Ultra low-cost general teleoperation interface for robot manipulation

Yanwen Zou, Zhaoye Zhou, Chenyang Shi, Zewei Ye et al. - 2025 - [arXiv:2509.02437](https://arxiv.org/abs/2509.02437) - `research_papers/4_leader_follower_and_VR/2509.02437_u_arm_ultra_low_cost_general_teleoperation_interface_for_rob.pdf`

**Abstract.** We propose U-Arm, a low-cost and rapidly adaptable leader-follower teleoperation framework designed to interface with most of commercially available robotic arms. Our system supports teleoperation through three structurally distinct 3D-printed leader arms that share consistent control logic, enabling seamless compatibility with diverse commercial robot configurations. Compared with previous open-source leader-follower interfaces, we further optimized both the mechanical design and servo selection, achieving a bill of materials (BOM) cost of only \$50.5 for the 6-DoF leader arm and \$56.8 for the 7-DoF version. To enhance usability, we mitigate the common challenge in controlling redundant degrees of freedom by %engineering methods mechanical and control optimizations. Experimental results demonstrate that U-Arm achieves 39\% higher data collection efficiency and comparable task success rates across multiple manipulation scenarios compared with Joycon, another low-cost teleoperation interface. We have open-sourced all CAD models of three configs and also provided simulation support for validating teleoperation workflows. We also open-sourced real-world manipulation data collected with U-Arm. The project website is https://github.com/MINT-SJTU/LeRobot-Anything-U-Arm.

**Problem statement.** Leader-follower interfaces are still too costly or too specific to one arm, and redundant degrees of freedom are hard to control.

**What they achieved.** U-ARM: three 3D-printed leader-arm configurations that adapt to most commercial arms, at a bill of materials of $50.5 (6-DoF) and $56.8 (7-DoF). It achieved 39% higher data-collection efficiency than a Joy-Con controller with comparable task success, and produced trajectories closer to natural human motion. A known limitation is servo-connector looseness after long use.

**Relevance to this project.** A direct comparison of a leader arm with a handheld gamepad-type controller.

### 29. KUKAloha: A General, Low-Cost, and Shared-Control based Teleoperation Framework for Construction Robot Arm

Yifan Xu, Qizhang Shen, Vineet Kamat, Carol Menassa - 2026 - [arXiv:2603.20129](https://arxiv.org/abs/2603.20129) - `research_papers/4_leader_follower_and_VR/2603.20129_kukaloha_a_general_low_cost_and_shared_control_based_teleope.pdf`

**Abstract.** This paper presents KUKAloha, a general, low-cost, and shared-control teleoperation framework designed for construction robot arms. The proposed system employs a leader-follower paradigm in which a lightweight leading arm enables intuitive human guidance for coarse robot motion, while an autonomous perception module based on AprilTag detection performs precise alignment and grasp execution. By explicitly decoupling human control from fine manipulation, KUKAloha improves safety and repeatability when operating large-scale manipulators. We implement the framework on a KUKA robot arm and conduct a usability study with representative construction manipulation tasks. Experimental results demonstrate that KUKAloha reduces operator workload, improves task completion efficiency, and provides a practical solution for scalable demonstration collection and shared human-robot control in construction environments.

**Problem statement.** Construction sites are hazardous, and large robot arms are hard to operate precisely and safely by hand.

**What they achieved.** KUKAloha: a lightweight leader arm gives coarse human guidance, while an AprilTag-based perception module does the precise alignment and grasp. Splitting the roles improves safety and repeatability; a usability study showed lower operator workload and better efficiency on construction-style tasks, and the framework can also collect demonstrations.

**Relevance to this project.** Shared control on a KUKA industrial arm: human does coarse motion, software does the precise part.

### 30. Open-TeleVision: Teleoperation with Immersive Active Visual Feedback

Xuxin Cheng, Jialong Li, Shiqi Yang, Ge Yang et al. - 2024 - [arXiv:2407.01512](https://arxiv.org/abs/2407.01512) - `research_papers/4_leader_follower_and_VR/2407.01512_open_television_teleoperation_with_immersive_active_visual_f.pdf`

**Abstract.** Teleoperation serves as a powerful method for collecting on-robot data essential for robot learning from demonstrations. The intuitiveness and ease of use of the teleoperation system are crucial for ensuring high-quality, diverse, and scalable data. To achieve this, we propose an immersive teleoperation system Open-TeleVision that allows operators to actively perceive the robot's surroundings in a stereoscopic manner. Additionally, the system mirrors the operator's arm and hand movements on the robot, creating an immersive experience as if the operator's mind is transmitted to a robot embodiment. We validate the effectiveness of our system by collecting data and training imitation learning policies on four long-horizon, precise tasks (Can Sorting, Can Insertion, Folding, and Unloading) for 2 different humanoid robots and deploy them in the real world. The system is open-sourced at: https://robot-tv.github.io/

**Problem statement.** Teleoperation data quality depends on how intuitive the interface is, and a flat 2D video feed limits an operator's spatial understanding.

**What they achieved.** Open-TeleVision streams stereoscopic video with an actuated neck for active viewing and mirrors the operator's arm and hand motion on the robot. It collected data and trained imitation-learning policies for four long-horizon precision tasks on two humanoids. A user study showed stereo perception matters. Missing: haptic feedback.

**Relevance to this project.** VR-style immersive teleoperation for comparison with the flat-screen camera approach.

### 31. Bunny-VisionPro: Real-Time Bimanual Dexterous Teleoperation for Imitation Learning

Runyu Ding, Yuzhe Qin, Jiyue Zhu, Chengzhe Jia et al. - 2024 - [arXiv:2407.03162](https://arxiv.org/abs/2407.03162) - `research_papers/4_leader_follower_and_VR/2407.03162_bunny_visionpro_real_time_bimanual_dexterous_teleoperation_f.pdf`

**Abstract.** Teleoperation is a crucial tool for collecting human demonstrations, but controlling robots with bimanual dexterous hands remains a challenge. Existing teleoperation systems struggle to handle the complexity of coordinating two hands for intricate manipulations. We introduce Bunny-VisionPro, a real-time bimanual dexterous teleoperation system that leverages a VR headset. Unlike previous vision-based teleoperation systems, we design novel low-cost devices to provide haptic feedback to the operator, enhancing immersion. Our system prioritizes safety by incorporating collision and singularity avoidance while maintaining real-time performance through innovative designs. Bunny-VisionPro outperforms prior systems on a standard task suite, achieving higher success rates and reduced task completion times. Moreover, the high-quality teleoperation demonstrations improve downstream imitation learning performance, leading to better generalizability. Notably, Bunny-VisionPro enables imitation learning with challenging multi-stage, long-horizon dexterous manipulation tasks, which have rarely been addressed in previous work. Our system's ability to handle bimanual manipulations while prioritizing safety and real-time performance makes it a powerful tool for advancing dexterous manipulation and imitation learning.

**Problem statement.** Coordinating two dexterous hands with a VR headset is hard to do in real time and safely.

**What they achieved.** Bunny-VisionPro: a Vision Pro-based bimanual teleoperation system with low-cost haptic feedback devices and collision and singularity avoidance while staying real time. It beat earlier systems on a standard task suite with higher success and shorter times, and the demonstrations improved imitation learning on multi-stage long-horizon tasks.

**Relevance to this project.** Treats singularity and collision avoidance as part of teleoperation; this project handles singularities by alarm recovery (Clear error).

### 32. LeVR: A Modular VR Teleoperation Framework for Imitation Learning in Dexterous Manipulation

Zhengyang Kris Weng, Matthew L. Elwin, Han Liu - 2025 - [arXiv:2509.14349](https://arxiv.org/abs/2509.14349) - `research_papers/4_leader_follower_and_VR/2509.14349_levr_a_modular_vr_teleoperation_framework_for_imitation_lear.pdf`

**Abstract.** We introduce LeVR, a modular software framework designed to bridge two critical gaps in robotic imitation learning. First, it provides robust and intuitive virtual reality (VR) teleoperation for data collection using robot arms paired with dexterous hands, addressing a common limitation in existing systems. Second, it natively integrates with the powerful LeRobot imitation learning (IL) framework, enabling the use of VR-based teleoperation data and streamlining the demonstration collection process. To demonstrate LeVR, we release LeFranX, an open-source implementation for the Franka FER arm and RobotEra XHand, two widely used research platforms. LeFranX delivers a seamless, end-to-end workflow from data collection to real-world policy deployment. We validate our system by collecting a public dataset of 100 expert demonstrations and use it to successfully fine-tune state-of-the-art visuomotor policies. We provide our open-source framework, implementation, and dataset to accelerate IL research for the robotics community.

**Problem statement.** VR teleoperation systems poorly support multi-fingered hands, and they don't plug into the LeRobot learning framework.

**What they achieved.** LeVR, a modular VR teleoperation framework integrated with LeRobot, with LeFranX as an implementation for a Franka arm and an XHand. It showed low-latency teleoperation, released a public dataset of 100 expert demonstrations, and fine-tuned state-of-the-art visuomotor policies from it.

**Relevance to this project.** Another data-pipeline reference for LeRobot-format collection.

### 33. CaFe-TeleVision: A Coarse-to-Fine Teleoperation System with Immersive Situated Visualization for Enhanced Ergonomics

Zixin Tang, Yiming Chen, Quentin Rouxel, Dianxi Li et al. - 2025 - [arXiv:2512.14270](https://arxiv.org/abs/2512.14270) - `research_papers/4_leader_follower_and_VR/2512.14270_cafe_television_a_coarse_to_fine_teleoperation_system_with_i.pdf`

**Abstract.** Teleoperation presents a promising paradigm for remote control and robot proprioceptive data collection. Despite recent progress, current teleoperation systems still suffer from limitations in efficiency and ergonomics, particularly in challenging scenarios. In this paper, we propose CaFe-TeleVision, a coarse-to-fine teleoperation system with immersive situated visualization for enhanced ergonomics. At its core, a coarse-to-fine control mechanism is proposed in the retargeting module to bridge workspace disparities, jointly optimizing efficiency and physical ergonomics. To stream immersive feedback with adequate visual cues for human vision systems, an on-demand situated visualization technique is integrated in the perception module, which reduces the cognitive load for multi-view processing. The system is built on a humanoid collaborative robot and validated with six challenging bimanual manipulation tasks. User study among 24 participants confirms that CaFe-TeleVision enhances ergonomics with statistical significance, indicating a lower task load and a higher user acceptance during teleoperation. Quantitative results also validate the superior performance of our system across six tasks, surpassing comparative methods by up to 28.89% in success rate and accelerating by 26.81% in completion time. Project webpage: https://clover-cuhk.github.io/cafe_television/

**Problem statement.** Current teleoperation systems have efficiency and ergonomics problems, especially when the operator's workspace differs from the robot's.

**What they achieved.** CaFe-TeleVision: a coarse-to-fine retargeting mechanism that bridges workspace differences, plus on-demand situated visualization that reduces the effort of watching several camera views. Built on a humanoid cobot and tested on six bimanual tasks, it improved ergonomics with statistical significance (user study, 24 participants), success rate by up to 28.89% and completion time by 26.81% over comparison methods.

**Relevance to this project.** Coarse-to-fine control is related to the clutch/scale idea used in the camera app.


---

## Trajectory ik safety shared control

### 34. Jerk-limited Real-time Trajectory Generation with Arbitrary Target States

Lars Berscheid, Torsten Kröger - 2021 - [arXiv:2105.04830](https://arxiv.org/abs/2105.04830) - `research_papers/5_trajectory_ik_safety_shared_control/2105.04830_jerk_limited_real_time_trajectory_generation_with_arbitrary_.pdf`

**Abstract.** We present Ruckig, an algorithm for Online Trajectory Generation (OTG) respecting third-order constraints and complete kinematic target states. Given any initial state of a system with multiple Degrees of Freedom (DoFs), Ruckig calculates a time-optimal trajectory to an arbitrary target state defined by its position, velocity, and acceleration limited by velocity, acceleration, and jerk constraints. The proposed algorithm and implementation allows three contributions: (1) To the best of our knowledge, we derive the first time-optimal OTG algorithm for arbitrary, multi-dimensional target states, in particular including non-zero target acceleration. (2) This is the first open-source prototype of time-optimal OTG with limited jerk and complete time synchronization for multiple DoFs. (3) Ruckig allows for directional velocity and acceleration limits, enabling robots to better use their dynamical resources. We evaluate the robustness and real-time capability of the proposed algorithm on a test suite with over 1,000,000,000 random trajectories as well as in real-world applications.

**Problem statement.** Robots that react to sensor input need a new trajectory generated in real time from any current state, respecting velocity, acceleration and jerk limits.

**What they achieved.** Ruckig: a time-optimal online trajectory generator for arbitrary target states (position, velocity and acceleration), with jerk limits and time synchronization across degrees of freedom. It is the first open-source prototype of this kind, supports directional limits, and was tested on over a billion random trajectories and on real applications.

**Relevance to this project.** The idea behind this project's S-curve smoother (limit acceleration and jerk so noisy commands never become jerks); Ruckig does the same more generally. The conclusion text was not captured by my extraction, so this entry rests on the abstract.

### 35. Online Generation of Collision-Free Trajectories in Dynamic Environments

Nermin Covic, Bakir Lacevic - 2026 - [arXiv:2603.00759](https://arxiv.org/abs/2603.00759) - `research_papers/5_trajectory_ik_safety_shared_control/2603.00759_online_generation_of_collision_free_trajectories_in_dynamic_.pdf`

**Abstract.** In this paper, we present an online method for converting an arbitrary geometric path, represented by a sequence of states, and generated by any planner (e.g., sampling-based planners such as RRT or PRM, search-based planners such as ARA*, etc.), into a kinematically feasible, jerk-limited trajectory. The method generates a sequence of quintic/quartic splines that can be discretized at a user-specified control rate and streamed to a low-level robot controller. Our approach enables real-time adaptation to environmental changes and can be re-invoked at any instant to generate a new trajectory from the robot's current state to a desired target state or sequence of states. Under a bounded-obstacle-velocity assumption, the method provides conditional stopping-safety guarantees over a finite time interval in dynamic environments, while allowing bounded geometric deviation from the original path. Kinematic constraints, including jerk limits, are explicitly considered. We validate the approach in a comparative simulation study against a competing method, demonstrating favorable behavior w.r.t. smoothness, computational time, and real-time performance, particularly with frequent target-state changes (up to 1 [kHz]). Real-robot experiments demonstrate applicability in real-world scenarios, including scenarios with a human as an obstacle.

**Problem statement.** Paths from planners such as RRT or PRM are only geometric, and need to become smooth, kinematically feasible trajectories that can be re-planned in real time in dynamic environments.

**What they achieved.** An online method that turns any path into a jerk-limited sequence of quintic/quartic splines, streamable at a chosen control rate and re-invocable at any moment. Under a bounded-obstacle-velocity assumption it gives conditional stopping-safety guarantees. In simulation it was better than a competing method on smoothness, computation time and real-time performance, including target changes up to 1 kHz, and real-robot experiments included a human as an obstacle.

**Relevance to this project.** Related to the idea of continually re-targeting a smooth trajectory generator from a changing goal.

### 36. User-customizable Shared Control for Robot Teleoperation via Virtual Reality

Rui Luo, Mark Zolotas, Drake Moore, Taskin Padir - 2024 - [arXiv:2403.13177](https://arxiv.org/abs/2403.13177) - `research_papers/5_trajectory_ik_safety_shared_control/2403.13177_user_customizable_shared_control_for_robot_teleoperation_via.pdf`

**Abstract.** Shared control can ease and enhance a human operator's ability to teleoperate robots, particularly for intricate tasks demanding fine control over multiple degrees of freedom. However, the arbitration process dictating how much autonomous assistance to administer in shared control can confuse novice operators and impede their understanding of the robot's behavior. To overcome these adverse side-effects, we propose a novel formulation of shared control that enables operators to tailor the arbitration to their unique capabilities and preferences. Unlike prior approaches to customizable shared control where users could indirectly modify the latent parameters of the arbitration function by issuing a feedback command, we instead make these parameters observable and directly editable via a virtual reality (VR) interface. We present our user-customizable shared control method for a teleoperation task in SE(3), known as the buzz wire game. A user study is conducted with participants teleoperating a robotic arm in VR to complete the game. The experiment spanned two weeks per subject to investigate longitudinal trends. Our findings reveal that users allowed to interactively tune the arbitration parameters across trials generalize well to adaptations in the task, exhibiting improvements in precision and fluency over direct teleoperation and conventional shared control.

**Problem statement.** In shared control the rules deciding how much autonomous help to give confuse novice operators.

**What they achieved.** A formulation where the arbitration parameters are visible and directly editable by the operator in VR, tested on a buzz-wire game in SE(3) in a two-week-per-subject longitudinal study. Users who tuned the parameters showed improved precision and fluency over direct teleoperation and conventional shared control, with fewer collisions and less input jerk, and adapted better to task changes.

**Relevance to this project.** Supports letting users tune assistance, e.g. the speed slider and soft limits in the apps.

### 37. Effects of Shared Control on Cognitive Load and Trust in Teleoperated Trajectory Tracking

Jiahe Pan, Jonathan Eden, Denny Oetomo, Wafa Johal - 2024 - [arXiv:2402.02758](https://arxiv.org/abs/2402.02758) - `research_papers/5_trajectory_ik_safety_shared_control/2402.02758_effects_of_shared_control_on_cognitive_load_and_trust_in_tel.pdf`

**Abstract.** Teleoperation is increasingly recognized as a viable solution for deploying robots in hazardous environments. Controlling a robot to perform a complex or demanding task may overload operators resulting in poor performance. To design a robot controller to assist the human in executing such challenging tasks, a comprehensive understanding of the interplay between the robot's autonomous behavior and the operator's internal state is essential. In this paper, we investigate the relationships between robot autonomy and both the human user's cognitive load and trust levels, and the potential existence of three-way interactions in the robot-assisted execution of the task. Our user study (N=24) results indicate that while the autonomy level influences the teleoperator's perceived cognitive load and trust, there is no clear interaction between these factors. Instead, these elements appear to operate independently, thus highlighting the need to consider both cognitive load and trust as distinct but interrelated factors in varying the robot autonomy level in shared-control settings. This insight is crucial for the development of more effective and adaptable assistive robotic systems.

**Problem statement.** How much autonomy a robot should have during teleoperation is unclear, because it can reduce operator load but also affect trust.

**What they achieved.** A user study (N=24) found robot autonomy level affects perceived cognitive load and trust, but found no clear interaction between the two; the objective physiological and dual-task measures did not agree with the questionnaire results. The authors suggest studying a continuous range of autonomy rather than high/low.

**Relevance to this project.** Guidance for evaluating assistance features through both subjective and objective measures.

### 38. Towards Universal Shared Control in Teleoperation Without Haptic Feedback

Max Grobbel, Tristan Schneider, Sören Hohmann - 2025 - [arXiv:2506.23624](https://arxiv.org/abs/2506.23624) - `research_papers/5_trajectory_ik_safety_shared_control/2506.23624_towards_universal_shared_control_in_teleoperation_without_ha.pdf`

**Abstract.** Teleoperation with non-haptic VR controllers deprives human operators of critical motion feedback. We address this by embedding a multi-objective optimization problem that converts user input into collision-free UR5e joint trajectories while actively suppressing liquid slosh in a glass. The controller maintains 13 ms average planning latency, confirming real-time performance and motivating the augmentation of this teleoperation approach to further objectives.

**Problem statement.** Teleoperating with non-haptic VR controllers gives the operator no motion feedback, which is risky for tasks like carrying a liquid.

**What they achieved.** A multi-objective optimizer converts VR-controller input into collision-free UR5e joint trajectories while suppressing liquid slosh in a glass. The abstract reports 13 ms average planning latency and the conclusion 9 ms, so real-time capable either way. Comparing two weightings significantly reduced slosh at the cost of tracking accuracy. Controlled user studies are still needed.

**Relevance to this project.** A short example of filtering/optimizing operator input into safe joint trajectories on a UR cobot.

### 39. Manipulability optimization for multi-arm teleoperation

Florian Kennel-Maushart, Roi Poranne, Stelian Coros - 2021 - [arXiv:2102.05414](https://arxiv.org/abs/2102.05414) - `research_papers/5_trajectory_ik_safety_shared_control/2102.05414_manipulability_optimization_for_multi_arm_teleoperation.pdf`

**Abstract.** Teleoperation provides a way for human operators to guide robots in situations where full autonomy is challenging or where direct human intervention is required. It can also be an important tool to teach robots in order to achieve autonomous behaviour later on. The increased availability of collaborative robot arms and Virtual Reality (VR) devices provides ample opportunity for development of novel teleoperation methods. Since robot arms are often kinematically different from human arms, mapping human motions to a robot in real-time is not trivial. Additionally, a human operator might steer the robot arm toward singularities or its workspace limits, which can lead to undesirable behaviour. This is further accentuated for the orchestration of multiple robots. In this paper, we present a VR interface targeted to multi-arm payload manipulation, which can closely match real-time input motion. Allowing the user to manipulate the payload rather than mapping their motions to individual arms we are able to simultaneously guide multiple collaborative arms. By releasing a single rotational degree of freedom, and by using a local optimization method, we can improve each arm's manipulability index, which in turn lets us avoid kinematic singularities and workspace limitations. We apply our approach to predefined trajectories as well as real-time teleoperation on different robot arms and compare performance in terms of end effector position error and relevant joint motion metrics.

**Problem statement.** A human operator can steer a robot arm into singularities or workspace limits, especially when several arms carry one payload.

**What they achieved.** A VR interface for multi-arm payload manipulation: the user moves the payload, one rotational degree of freedom is released, and a local optimization raises each arm's manipulability index. It improved singularity and workspace-limit avoidance on predefined trajectories and in real-time teleoperation on different arms, and is computationally cheap.

**Relevance to this project.** Direct background for the singularity alarms (robot mode 9) seen with the Dobot and for keeping the arm away from limits.


---

## Imitation learning and datasets

### 40. Diffusion Policy: Visuomotor Policy Learning via Action Diffusion

Cheng Chi, Zhenjia Xu, Siyuan Feng, Eric Cousineau et al. - 2023 - [arXiv:2303.04137](https://arxiv.org/abs/2303.04137) - `research_papers/6_imitation_learning_and_datasets/2303.04137_diffusion_policy_visuomotor_policy_learning_via_action_diffu.pdf`

**Abstract.** This paper introduces Diffusion Policy, a new way of generating robot behavior by representing a robot's visuomotor policy as a conditional denoising diffusion process. We benchmark Diffusion Policy across 12 different tasks from 4 different robot manipulation benchmarks and find that it consistently outperforms existing state-of-the-art robot learning methods with an average improvement of 46.9%. Diffusion Policy learns the gradient of the action-distribution score function and iteratively optimizes with respect to this gradient field during inference via a series of stochastic Langevin dynamics steps. We find that the diffusion formulation yields powerful advantages when used for robot policies, including gracefully handling multimodal action distributions, being suitable for high-dimensional action spaces, and exhibiting impressive training stability. To fully unlock the potential of diffusion models for visuomotor policy learning on physical robots, this paper presents a set of key technical contributions including the incorporation of receding horizon control, visual conditioning, and the time-series diffusion transformer. We hope this work will help motivate a new generation of policy learning techniques that are able to leverage the powerful generative modeling capabilities of diffusion models. Code, data, and training details is publicly available diffusion-policy.cs.columbia.edu

**Problem statement.** Predicting robot actions from demonstrations is hard because action distributions are multimodal, high-dimensional and need precision.

**What they achieved.** Diffusion Policy represents the visuomotor policy as a conditional denoising diffusion process, with receding-horizon control, visual conditioning and a transformer variant. The abstract reports an average 46.9% improvement over state-of-the-art methods on 12 tasks from 4 benchmarks (the conclusion counts 15 tasks across simulation and the real world), and stable training.

**Relevance to this project.** A downstream consumer of the demonstration data a teleop rig like this could collect.

### 41. Universal Manipulation Interface: In-The-Wild Robot Teaching Without In-The-Wild Robots

Cheng Chi, Zhenjia Xu, Chuer Pan, Eric Cousineau et al. - 2024 - [arXiv:2402.10329](https://arxiv.org/abs/2402.10329) - `research_papers/6_imitation_learning_and_datasets/2402.10329_universal_manipulation_interface_in_the_wild_robot_teaching_.pdf`

**Abstract.** We present Universal Manipulation Interface (UMI) -- a data collection and policy learning framework that allows direct skill transfer from in-the-wild human demonstrations to deployable robot policies. UMI employs hand-held grippers coupled with careful interface design to enable portable, low-cost, and information-rich data collection for challenging bimanual and dynamic manipulation demonstrations. To facilitate deployable policy learning, UMI incorporates a carefully designed policy interface with inference-time latency matching and a relative-trajectory action representation. The resulting learned policies are hardware-agnostic and deployable across multiple robot platforms. Equipped with these features, UMI framework unlocks new robot manipulation capabilities, allowing zero-shot generalizable dynamic, bimanual, precise, and long-horizon behaviors, by only changing the training data for each task. We demonstrate UMI's versatility and efficacy with comprehensive real-world experiments, where policies learned via UMI zero-shot generalize to novel environments and objects when trained on diverse human demonstrations. UMI's hardware and software system is open-sourced at https://umi-gripper.github.io.

**Problem statement.** Teleoperation has high setup costs, while in-the-wild human video has a large embodiment gap to robots.

**What they achieved.** UMI: hand-held grippers for portable, low-cost data collection plus a policy interface with inference-time latency matching and relative-trajectory actions, giving hardware-agnostic policies. Policies trained on diverse human demonstrations generalized zero-shot to new environments and objects, and handled dynamic, bimanual and long-horizon tasks.

**Relevance to this project.** An alternative to teleoperation for gathering demonstrations.

### 42. DROID: A Large-Scale In-The-Wild Robot Manipulation Dataset

Alexander Khazatsky, Karl Pertsch, Suraj Nair, Ashwin Balakrishna et al. - 2024 - [arXiv:2403.12945](https://arxiv.org/abs/2403.12945) - `research_papers/6_imitation_learning_and_datasets/2403.12945_droid_a_large_scale_in_the_wild_robot_manipulation_dataset.pdf`

**Abstract.** The creation of large, diverse, high-quality robot manipulation datasets is an important stepping stone on the path toward more capable and robust robotic manipulation policies. However, creating such datasets is challenging: collecting robot manipulation data in diverse environments poses logistical and safety challenges and requires substantial investments in hardware and human labour. As a result, even the most general robot manipulation policies today are mostly trained on data collected in a small number of environments with limited scene and task diversity. In this work, we introduce DROID (Distributed Robot Interaction Dataset), a diverse robot manipulation dataset with 76k demonstration trajectories or 350 hours of interaction data, collected across 564 scenes and 84 tasks by 50 data collectors in North America, Asia, and Europe over the course of 12 months. We demonstrate that training with DROID leads to policies with higher performance and improved generalization ability. We open source the full dataset, policy learning code, and a detailed guide for reproducing our robot hardware setup.

**Problem statement.** Robot manipulation datasets are collected in few environments with limited scene and task diversity.

**What they achieved.** DROID: 76k demonstration trajectories (350 hours) across 564 scenes and 84 tasks, collected by 50 people on three continents over 12 months. Training with it gives higher performance and better generalization. Dataset, learning code and a hardware guide are open source.

**Relevance to this project.** Shows the scale and diversity that teleoperation data collection can reach. The conclusion text was not captured by my extraction (only an appendix), so this entry rests on the abstract.

### 43. How to Train Your Robots? The Impact of Demonstration Modality on Imitation Learning

Haozhuo Li, Yuchen Cui, Dorsa Sadigh - 2025 - [arXiv:2503.07017](https://arxiv.org/abs/2503.07017) - `research_papers/6_imitation_learning_and_datasets/2503.07017_how_to_train_your_robots_the_impact_of_demonstration_modalit.pdf`

**Abstract.** Imitation learning is a promising approach for learning robot policies with user-provided data. The way demonstrations are provided, i.e., demonstration modality, influences the quality of the data. While existing research shows that kinesthetic teaching (physically guiding the robot) is preferred by users for the intuitiveness and ease of use, the majority of existing manipulation datasets were collected through teleoperation via a VR controller or spacemouse. In this work, we investigate how different demonstration modalities impact downstream learning performance as well as user experience. Specifically, we compare low-cost demonstration modalities including kinesthetic teaching, teleoperation with a VR controller, and teleoperation with a spacemouse controller. We experiment with three table-top manipulation tasks with different motion constraints. We evaluate and compare imitation learning performance using data from different demonstration modalities, and collected subjective feedback on user experience. Our results show that kinesthetic teaching is rated the most intuitive for controlling the robot and provides cleanest data for best downstream learning performance. However, it is not preferred as the way for large-scale data collection due to the physical load. Based on such insight, we propose a simple data collection scheme that relies on a small number of kinesthetic demonstrations mixed with data collected through teleoperation to achieve the best overall learning performance while maintaining low data-collection effort.

**Problem statement.** It is unclear how the way demonstrations are given (kinesthetic teaching, VR controller, SpaceMouse) affects the data and the learned policy.

**What they achieved.** Compared the three modalities on three table-top tasks. Kinesthetic teaching was rated most intuitive and gave the cleanest data, but its physical load makes it poor for large-scale collection. A mix of a few kinesthetic demonstrations with teleoperation data gave policies with 20% higher success on average than single-modality data.

**Relevance to this project.** Backs this project's Hand drag button: kinesthetic guidance is a good complement to teleoperation.

### 44. Leveraging Haptic Feedback to Improve Data Quality and Quantity for Deep Imitation Learning Models

Catie Cuan, Allison Okamura, Mohi Khansari - 2022 - [arXiv:2211.03020](https://arxiv.org/abs/2211.03020) - `research_papers/6_imitation_learning_and_datasets/2211.03020_leveraging_haptic_feedback_to_improve_data_quality_and_quant.pdf`

**Abstract.** Learning from demonstration is a proven technique to teach robots new skills. Data quality and quantity play a critical role in the performance of models trained using data collected from human demonstrations. In this paper we enhance an existing teleoperation data collection system with real-time haptic feedback to the human demonstrators; we observe improvements in the collected data throughput and in the performance of autonomous policies using models trained with the data. Our experimental testbed was a mobile manipulator robot that opened doors with latch handles. Evaluation of teleoperated data collection on eight real conference room doors found that adding haptic feedback improved data throughput by 6%. We additionally used the collected data to train six image-based deep imitation learning models, three with haptic feedback and three without it. These models were used to implement autonomous door-opening with the same type of robot used during data collection. A policy from a imitation learning model trained with data collected while the human demonstrators received haptic feedback performed on average 11% better than its counterpart trained with data collected without haptic feedback, indicating that haptic feedback provided during data collection resulted in improved autonomous policies.

**Problem statement.** Demonstration data quality and quantity limit imitation learning, and plain teleoperation gives the demonstrator no feeling of contact.

**What they achieved.** Added real-time haptic feedback to a teleoperation data-collection rig and tested it on a mobile manipulator opening doors. Haptic feedback raised data throughput by 6% (the conclusion also reports demonstrators 9.5% more successful), and policies trained on that data performed on average 11% better in autonomous door opening.

**Relevance to this project.** More evidence that operator feedback improves data quality.
