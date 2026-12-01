"""Actual OpenCV projection/pose integration, synthetic coordinates, no webcam."""
import importlib.util
import unittest
from fatigueguard.vision import estimate_pose


@unittest.skipUnless(importlib.util.find_spec('cv2') and importlib.util.find_spec('numpy'), 'OpenCV/NumPy runtime required')
class PoseIntegrationTests(unittest.TestCase):
    def project_and_estimate(self, degrees):
        import cv2
        import numpy as np
        # Independent synthetic physical scene: y points upward, neutral turns
        # the face toward camera; downward tilt brings forehead toward camera.
        model=np.array([(0,0,0),(0,-330,-65),(-225,170,-135),(225,170,-135),(-150,-150,-125),(150,-150,-125)],dtype='float64')
        camera=np.array([[640.,0,320],[0,640,240],[0,0,1]])
        points,_=cv2.projectPoints(model,np.array([np.deg2rad(180+degrees),0,0]),
                                  np.array([0.,0.,1800.]),camera,np.zeros((4,1)))
        return estimate_pose(points.reshape(-1,2),640,480)

    def test_neutral_pitch(self):
        solved,pitch,yaw,roll=self.project_and_estimate(0)
        self.assertTrue(solved)
        self.assertAlmostEqual(pitch,0,places=4)
        self.assertLess(abs(yaw),1)
        self.assertLess(abs(roll),1)

    def test_downward_tilt_positive_and_upward_negative(self):
        for degrees in [-30,-20,-10,10,20,30]:
            solved,pitch,_,_=self.project_and_estimate(degrees)
            self.assertTrue(solved)
            self.assertAlmostEqual(pitch,degrees,places=4)
