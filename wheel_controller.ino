// Wheel Controller with Auto-Centering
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

// Variables
int wheelPosition = 0;
int brakeValue = 0;
int accelValue = 0;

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
  Serial.println("--------------------------------");
}

void loop() {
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
  
  // Auto-center the wheel
  centerWheel();
  
  // Small delay for stability
  delay(20);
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
