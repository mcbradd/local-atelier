"""Perfect controls, strict threshold and targeted mutations for the native grader."""
import unittest

import numpy as np
import cv2

from compare import chroma_mask, color_observations, locate, mark_rows, rgb_rows, row
from events import candidate_times, reference_interval


class Tests(unittest.TestCase):
    def setUp(self):
        rng=np.random.default_rng(2026)
        self.image=rng.integers(0,256,(140,220,3),dtype=np.uint8)
        self.ends=[(70,70),(170,70)]
        self.perfect=list(mark_rows(3,self.image,self.image,"models","test endpoints",self.ends))
        self.assertTrue(all(r["passed"] for r in self.perfect))

    def test_exact_boundary(self):
        for value,expected in [(4.999999,True),(5.,False),(5.000001,False)]:
            self.assertEqual(row("models","boundary",3,value,100,"px")["passed"],expected)
        for invalid in [np.nan,np.inf,-1]:
            with self.assertRaises(ValueError):row("models","invalid",3,invalid,100,"px")
        with self.assertRaises(ValueError):row("models","invalid scale",3,0,0,"px")

    def test_six_percent_feature_offset(self):
        moved=np.roll(self.image,6,axis=1)
        scores=list(mark_rows(3,self.image,moved,"models","hub",self.ends))
        self.assertEqual([r["percent"] for r in scores],[6.,6.,6.])
        self.assertTrue(all(not r["passed"] for r in scores))

    def test_frozen_and_reversed_paths(self):
        sequence=[np.roll(self.image,n,axis=1) for n in (0,12,24)]
        for category,bad in [("physics",[sequence[0]]*3),("camera control",sequence[::-1])]:
            misses=[]
            for n,(src,cand) in enumerate(zip(sequence,bad)):
                marks=[(x+n*12,y) for x,y in self.ends]
                misses.extend(r for r in mark_rows(n,src,cand,category,"track",marks) if not r["passed"])
            self.assertTrue(misses)

    def test_erased_effect(self):
        ref=np.zeros((100,100,3),np.uint8)
        ref[40:60,30:70]=[255,90,20]
        dst=np.zeros_like(ref)
        cfg=[["sparks","effects",[0,0,1,1],[0,130,130],[30,255,255]]]
        rows=list(color_observations(2,ref,dst,cfg,[]))
        self.assertTrue(any(r["reason"]=="required visible class absent" for r in rows))
        self.assertTrue(all(r["passed"] for r in color_observations(2,ref,ref,cfg,[])))
        self.assertTrue(any(not r["passed"] for r in color_observations(2,dst,ref,cfg,[])))

    def test_highlight_shift(self):
        ref=np.full((12,12,3),130,dtype=np.uint8)
        cand=ref.copy()
        cand[:,:,2]+=14
        by_name={r["name"]:r for r in rgb_rows(2,"lit paint",ref,cand,"lighting")}
        self.assertFalse(by_name["lit paint.B"]["passed"])
        self.assertTrue(by_name["lit paint.R"]["passed"])

    def test_event_shift(self):
        vals=[0]*5+list(range(1,21))+[20]*6
        event=reference_interval(vals)
        times=candidate_times(vals,event)
        self.assertTrue(np.allclose(times,event["times"]))
        delayed=[0,0,0]+vals[:-3]
        pred=candidate_times(delayed,event)
        self.assertFalse(row("effects","shifted burst",0,abs(pred[0]-event["times"][0]),event["durationFrames"],"frames")["passed"])

    def test_repeated_texture(self):
        tex=np.tile(self.image[:12,:12],(12,20,1)).copy()
        self.assertIsNone(locate(tex,tex,[60,60],100)[0])

    def test_red_wrap(self):
        hsv=np.array([[[178,200,200],[2,200,200],[80,200,200]]],np.uint8)
        np.testing.assert_array_equal(chroma_mask(hsv,[169,80,30],[9,255,255]),[[True,True,False]])

    def test_silenced_graph(self):
        # A synthetic withheld cue, using the same normalized RMS unit as the mix check.
        wave=np.array([-.5,.5]*128)
        rms=lambda x:float(np.sqrt(np.mean(np.square(x))))
        self.assertTrue(row("sound","window RMS",0,abs(rms(wave)-rms(wave)),rms(wave),"linear RMS")["passed"])
        self.assertFalse(row("sound","window RMS",0,abs(rms(wave)-rms(wave*0)),rms(wave),"linear RMS")["passed"])


if __name__=="__main__":
    unittest.main()
