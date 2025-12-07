// Wheel Controller with Auto-Centering and Vibration
// Motor controller on pins 3 and 6 (PWM)
// Main wheel potentiometer on A0
// Brake potentiometer on A1
// Accelerate potentiometer on A2

// Motor control pins (PWM)
const int MOTOR_PIN_A = 9;  // One direction
const int MOTOR_PIN_B = 8;  // Other direction

// Potentiometer pins
const int WHEEL_POT = A0;   // Main wheel position
const int BRAKE_POT = A1;   // Brake pedal
const int ACCEL_POT = A2;   // Accelerator pedal

// Centering parameters
const int CENTER_VALUE = 235;      // Center position (0-1023 range, 512 is middle)
const int DEAD_ZONE = 10;          // Dead zone around center to prevent oscillation
const int MOTOR_SPEED = 255;       // Full speed for centering
const float SPRING_FACTOR = 1.5;   // Multiplier for snappy spring-back feel

// Vibration parameters (adjustable via Serial commands)
int vibrationIntensity = 80;       // 0-255: Vibration motor power (adjust this!)
int vibrationFrequency = 15;       // Milliseconds per half-cycle (lower = faster vibration)
bool vibrationEnabled = true;      // Toggle vibration on/off

// Variables
int wheelPosition = 0;
int brakeValue = 0;
int accelValue = 0;
bool vibrationDirection = true;    // Alternates for oscillation
unsigned long lastVibrationTime = 0;

void setup() {
  // Initialize serial communication
  Serial.begin(9600);
  
  // Set motor pins as outputs
  pinMode(MOTOR_PIN_A, OUTPUT);
  pinMode(MOTOR_PIN_B, OUTPUT);
  
  // Ensure motors are stopped at startup
  stopMotor();
  
  Serial.println("Wheel Controller Initialized");
  Serial.println("Format: WheelPos, Brake, Accelerate");
  Serial.println("Commands: V0-255 (vibration intensity), F5-50 (frequency ms), E0/1 (enable/disable)");
  Serial.println("--------------------------------");
}

void loop() {
  // Check for serial commands to adjust vibration
  handleSerialCommands();
  
  // Read all potentiometers
  wheelPosition = analogRead(WHEEL_POT);
  brakeValue = analogRead(BRAKE_POT);
  accelValue = analogRead(ACCEL_POT);
  
  // Print values to serial: Main wheel first, then brake (1), then accelerate (2)
  Serial.print(wheelPosition);
  Serial.print(", ");
  Serial.print(brakeValue);
  Serial.print(", ");
  Serial.println(accelValue);
  
  // Auto-center the wheel with vibration overlay
  centerWheelWithVibration();
  
  // Small delay for stability
  delay(20);
}

void handleSerialCommands() {
  if (Serial.available() > 0) {
    String command = Serial.readStringUntil('\n');
    command.trim();
    
    if (command.length() > 1) {
      char cmd = command.charAt(0);
      int value = command.substring(1).toInt();
      
      switch (cmd) {
        case 'V':  // Vibration intensity (0-255)
        case 'v':
          vibrationIntensity = constrain(value, 0, 255);
          Serial.print("Vibration intensity: ");
          Serial.println(vibrationIntensity);
          break;
          
        case 'F':  // Frequency in ms (5-50)
        case 'f':
          vibrationFrequency = constrain(value, 5, 50);
          Serial.print("Vibration frequency: ");
          Serial.print(vibrationFrequency);
          Serial.println("ms");
          break;
          
        case 'E':  // Enable/disable vibration (0 or 1)
        case 'e':
          vibrationEnabled = (value != 0);
          Serial.print("Vibration: ");
          Serial.println(vibrationEnabled ? "ON" : "OFF");
          break;
      }
    }
  }
}

void centerWheelWithVibration() {
  // Calculate error from center
  int error = wheelPosition - CENTER_VALUE;
  int absError = abs(error);
  
  // Update vibration timing
  unsigned long currentTime = millis();
  if (currentTime - lastVibrationTime >= vibrationFrequency) {
    vibrationDirection = !vibrationDirection;
    lastVibrationTime = currentTime;
  }
  
  // Check if within dead zone (considered centered)
  if (absError <= DEAD_ZONE) {
    // Only vibration when centered
    if (vibrationEnabled && vibrationIntensity > 0) {
      applyVibration(0);  // Pure vibration, no centering force
    } else {
      stopMotor();
    }
    return;
  }
  
  // Calculate centering speed - snappy and springy
  // Use proportional control with spring factor for snappiness
  int centeringSpeed = min(MOTOR_SPEED, (int)(absError * SPRING_FACTOR));
  centeringSpeed = max(centeringSpeed, 100);  // Minimum speed for responsiveness
  
  // Determine centering direction and add vibration overlay
  int finalSpeed;
  if (error > 0) {
    // Wheel is to the right of center, move left (negative)
    finalSpeed = -centeringSpeed;
  } else {
    // Wheel is to the left of center, move right (positive)
    finalSpeed = centeringSpeed;
  }
  
  // Apply centering with vibration overlay
  applyVibration(finalSpeed);
}

void applyVibration(int baseSpeed) {
  // Add oscillating vibration on top of base speed
  int vibrationOffset = 0;
  
  if (vibrationEnabled && vibrationIntensity > 0) {
    vibrationOffset = vibrationDirection ? vibrationIntensity : -vibrationIntensity;
  }
  
  int finalSpeed = baseSpeed + vibrationOffset;
  
  // Clamp to valid PWM range
  finalSpeed = constrain(finalSpeed, -255, 255);
  
  driveMotor(finalSpeed);
}

void centerWheel() {
  // Calculate error from center
  int error = wheelPosition - CENTER_VALUE;
  
  // Check if within dead zone (considered centered)
  if (abs(error) <= DEAD_ZONE) {
    stopMotor();
    return;
  }
  
  // Full send until we reach the deadzone
  if (error > 0) {
    // Wheel is to the right of center, move left
    driveMotor(-MOTOR_SPEED);
  } else {
    // Wheel is to the left of center, move right
    driveMotor(MOTOR_SPEED);
  }
}

void driveMotor(int speed) {
  // speed > 0: one direction
  // speed < 0: other direction
  
  if (speed > 0) {
    analogWrite(MOTOR_PIN_A, speed);
    analogWrite(MOTOR_PIN_B, 0);
  } else if (speed < 0) {
    analogWrite(MOTOR_PIN_A, 0);
    analogWrite(MOTOR_PIN_B, abs(speed));
  } else {
    stopMotor();
  }
}

void stopMotor() {
  analogWrite(MOTOR_PIN_A, 0);
  analogWrite(MOTOR_PIN_B, 0);
}
