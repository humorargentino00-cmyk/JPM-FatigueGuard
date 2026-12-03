"""Landmark ratios; no frames leave memory or are written to disk."""
import math
from .engine import Sample


def distance(a, b):
    return math.hypot(a[0]-b[0], a[1]-b[1])


def ratio(points, width, pairs):
    span = distance(points[width[0]], points[width[1]])
    return sum(distance(points[a], points[b]) for a,b in pairs)/(len(pairs)*span) if span > 1e-6 else 0.0


def estimate_pose(image_points, width, height):
    """Six-point generic pose. Positive pitch means down from a neutral face."""
    import cv2
    import numpy as np
    object_points=np.array([(0,0,0),(0,-330,-65),(-225,170,-135),(225,170,-135),(-150,-150,-125),(150,-150,-125)],dtype='float64')
    image_points=np.array(image_points,dtype='float64')
    matrix=np.array([[width,0,width/2],[0,width,height/2],[0,0,1]],dtype='float64')
    solved,rotation,_=cv2.solvePnP(object_points,image_points,matrix,np.zeros((4,1)),flags=cv2.SOLVEPNP_ITERATIVE)
    if not solved:
        return False,0.0,180.0,180.0
    rot,_=cv2.Rodrigues(rotation)
    pitch,yaw,roll=map(float,cv2.RQDecomp3x3(rot)[0])
    if roll > 90: roll-=180
    if roll < -90: roll+=180
    if pitch > 90: pitch-=180
    if pitch < -90: pitch+=180
    return True,pitch,yaw,roll


class Camera:
    def __init__(self, index=0):
        import cv2
        import mediapipe as mp
        self.cv2 = cv2
        self.capture = cv2.VideoCapture(index)
        try:
            if not self.capture.isOpened():
                raise OSError('Camera unavailable')
            self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            self.mesh = mp.solutions.face_mesh.FaceMesh(static_image_mode=False, max_num_faces=2,
                refine_landmarks=False, min_detection_confidence=.6, min_tracking_confidence=.6)
        except Exception:
            self.capture.release()
            raise

    def read(self, timestamp):
        import numpy as np
        ok, frame = self.capture.read()
        if not ok or frame is None:
            # A disconnected/stalled capture needs reopening. A valid frame with
            # no face below remains an unreliable observation, not a USB failure.
            raise OSError('Camera frame unavailable')
        h,w = frame.shape[:2]
        result = self.mesh.process(self.cv2.cvtColor(frame, self.cv2.COLOR_BGR2RGB))
        if not result.multi_face_landmarks or len(result.multi_face_landmarks) != 1:
            return Sample(timestamp, 0, 0, 0, False)
        landmarks=result.multi_face_landmarks[0].landmark
        p=[(v.x*w,v.y*h) for v in landmarks]
        ear=(ratio(p,(33,133),[(160,144),(158,153)])+ratio(p,(362,263),[(385,380),(387,373)]))/2
        mar=ratio(p,(61,291),[(13,14)])
        solved,pitch,yaw,roll=estimate_pose(image_points=[p[i] for i in [1,152,33,263,61,291]], width=w, height=h)
        # Reject clipped faces, very small faces and severe head turn.
        face_width=distance(p[33],p[263])
        reliable=solved and abs(yaw)<35 and abs(roll)<35 and face_width>w*.10 and all(.01<v.x<.99 and .01<v.y<.99 for v in [landmarks[1],landmarks[33],landmarks[263],landmarks[152]])
        return Sample(timestamp,ear,mar,pitch,bool(reliable))

    def close(self):
        self.capture.release()
        self.mesh.close()
