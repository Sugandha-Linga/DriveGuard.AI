
class FatigueStateManager:

    def __init__(self):

        self.DROWSY_THRESHOLD = 1.5
        self.CRITICAL_THRESHOLD = 3.0

        self.current_state = "NO FACE"

    def update_state(self, face_detected, closure_duration):

        previous_state = self.current_state

        # First check whether face is detected
        if not face_detected:

            self.current_state = "NO FACE"

        # Check critical condition
        elif closure_duration >= self.CRITICAL_THRESHOLD:

            self.current_state = "CRITICAL"

        # Check drowsy condition
        elif closure_duration >= self.DROWSY_THRESHOLD:

            self.current_state = "DROWSY"

        # Otherwise driver is normal
        else:

            self.current_state = "NORMAL"

        state_changed = previous_state != self.current_state

        return self.current_state, state_changed
