import unittest
from beeos import *

class TestBeeOS(unittest.TestCase):
    def test_population(self):
        self.assertTrue(validate(population()))
    def test_base85(self):
        self.assertEqual(len(ALPHABET),85)
        self.assertEqual(base85(85),"10")
        self.assertEqual(base85(1190),"E0")
    def test_frame(self):
        frame={"from":"GitBee","to":"GitBee/FLIP/000","kind":"SIGNAL","state":"U"}
        self.assertEqual(decodeb85(encodeb85(frame)),frame)
        with self.assertRaises(ValueError):encodeb85(dict(frame,to="outside"))
        with self.assertRaises(ValueError):encodeb85(dict(frame,kind="COMMAND"))
    def test_dag(self):
        p=population()
        self.assertTrue(all(x["parent"]=="GitBee" for x in p[1:]))
        self.assertEqual(sum(x["parent"] is not None for x in p),1190)

if __name__=="__main__": unittest.main()
