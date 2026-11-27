import json
import tempfile
import unittest
from pathlib import Path
import numpy as np

from pc.aubar_control.services.vision.recognition import Registry, Observation, unit_vector
from pc.aubar_control.services.vision.alerts import AlertPolicy


def vector(index):
    result = np.zeros(128, dtype=np.float32); result[index] = 1
    return result


class VisionTests(unittest.TestCase):
    def test_registration_persistence_matching_and_deletion(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'people.json'
            registry = Registry(path)
            self.assertEqual(registry.classify(vector(0))[0], 'empty')
            registry.add('Nahuel', [vector(0)])
            registry = Registry(path)
            self.assertEqual(registry.classify(vector(0)), ('known', 'Nahuel'))
            self.assertEqual(registry.classify(vector(1))[0], 'unknown')
            registry.add(' NAHUEL ', [vector(2)])
            self.assertEqual(len(registry.people), 1)
            registry.remove(registry.people[0]['id'])
            self.assertEqual(Registry(path).people, [])

    def test_ambiguous_identity_is_not_unknown(self):
        with tempfile.TemporaryDirectory() as directory:
            registry = Registry(Path(directory)/'people.json')
            registry.add('A', [vector(0)]); registry.add('B', [vector(0)])
            self.assertEqual(registry.classify(vector(0))[0], 'uncertain')

    def test_invalid_features_and_corrupt_registry_fail_closed(self):
        for v in ([0]*128, [float('nan')]*128, [1]*127):
            with self.assertRaises(ValueError): unit_vector(v)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'people.json'; path.write_text('{"version":9,"people":[]}')
            with self.assertRaises(ValueError): Registry(path)

    def test_alert_requires_continuous_unknown_face_and_cooldown(self):
        policy = AlertPolicy()
        face = Observation((20,20,100,100), 'unknown', 'Sin identificar')
        for now in (0, .5, 1, 1.5):
            self.assertFalse(policy.update([face], now, armed=True, enrolled=True))
        self.assertTrue(policy.update([face], 2, armed=True, enrolled=True))
        self.assertFalse(policy.update([face], 2.5, armed=True, enrolled=True))
        for now in np.arange(3, 32, .5): policy.update([face], float(now), armed=True, enrolled=True)
        self.assertTrue(policy.update([face], 32, armed=True, enrolled=True))

    def test_different_faces_quality_failure_and_loss_do_not_accumulate(self):
        for interruption in ([], [Observation((20,20,100,100), 'known', 'A')],
                             [Observation((20,20,100,100), 'unusable', 'Poca luz')],
                             [Observation((400,20,100,100), 'unknown', 'Otra')]):
            policy = AlertPolicy()
            face = Observation((20,20,100,100), 'unknown', 'Sin identificar')
            for now in (0,.5,1,1.5): policy.update([face], now, armed=True, enrolled=True)
            self.assertFalse(policy.update(interruption, 2, armed=True, enrolled=True))
            self.assertFalse(policy.update([face], 2.5, armed=True, enrolled=True))

    def test_no_alert_without_registration_or_arming_or_after_gap(self):
        face = Observation((20,20,100,100), 'unknown', 'Sin identificar')
        for armed, enrolled in ((False,True),(True,False)):
            policy = AlertPolicy()
            for now in (0,.5,1,1.5,2,2.5,3):
                self.assertFalse(policy.update([face], now, armed=armed, enrolled=enrolled))
        policy = AlertPolicy()
        for now in (0,.5,1,1.5,4):
            self.assertFalse(policy.update([face], now, armed=True, enrolled=True))

    def test_green_requires_same_known_identity_and_sustained_clean_scene(self):
        face = Observation((20,20,100,100), 'known', 'A')
        policy = AlertPolicy(target='known')
        for now in (0,.5,1,1.5):
            self.assertFalse(policy.update([face], now, armed=True, enrolled=True))
        self.assertTrue(policy.update([face], 2, armed=True, enrolled=True))
        self.assertFalse(policy.update([face], 2.5, armed=True, enrolled=True))
        for status in ('unknown','uncertain','unusable'):
            policy = AlertPolicy(target='known')
            for now in (0,.5,1,1.5): policy.update([face], now, armed=True, enrolled=True)
            mixed = [face, Observation((300,20,100,100),status,'Otra')]
            self.assertFalse(policy.update(mixed, 2, armed=True, enrolled=True))
            self.assertFalse(policy.update([face], 2.5, armed=True, enrolled=True))

    def test_identity_change_empty_registry_and_disarmed_never_produce_green(self):
        face = Observation((20,20,100,100), 'known', 'A')
        for armed,enrolled in ((False,True),(True,False)):
            policy = AlertPolicy(target='known')
            for now in (0,.5,1,1.5,2,2.5):
                self.assertFalse(policy.update([face],now,armed=armed,enrolled=enrolled))
        policy = AlertPolicy(target='known')
        for now in (0,.5,1,1.5): policy.update([face],now,armed=True,enrolled=True)
        other = Observation(face.box,'known','B')
        self.assertFalse(policy.update([other],2,armed=True,enrolled=True))


if __name__ == '__main__': unittest.main()
