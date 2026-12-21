"""Controls from separate exact identities, plus evidence and resource gates."""
from copy import deepcopy
from fractions import Fraction as Q
from unittest import TestCase

from logos.analytic37 import PERIODIC, ZETA, solve, verify


def _interval(r):
    return tuple(Q(*v) for v in r["certificate"]["interval"])


def _zeta_alternating(s, m=1024):
    # Even partial sum of eta is below eta; adding one term is above.
    # Odd/even grouping gives eta(s) = (1-2^(1-s)) zeta(s), s>1.
    p=sum((Q((-1)**(k+1),k**s) for k in range(1,m+1)),Q(0))
    scale=1-Q(1,2**(s-1))
    return p/scale,(p+Q(1,(m+1)**s))/scale


def _log_rational(num, den=1, m=24):
    # Let x=(r-1)/(r+1) in 2 arctanh(x). Integrating the geometric
    # series gives this entirely rational enclosure independent of Abel.
    x=Q(num-den,num+den)
    p=2*sum((x**(2*j+1)/(2*j+1) for j in range(m)),Q(0))
    return p,p+2*x**(2*m+1)/((2*m+1)*(1-x*x))


def _assert_contains(test, outer, inner):
    test.assertLessEqual(outer[0],inner[0])
    test.assertLessEqual(inner[1],outer[1])


class Analytic37(TestCase):
    def test_convex_zeta_bounds_contain_independent_alternating_oracle(self):
        for s in (2,3,5,10):
            own=_zeta_alternating(s)
            for n in (1,4,8,16):
                with self.subTest(s=s,n=n):
                    r=solve(dict(kind=ZETA,exponent=s,cutoff=n))
                    self.assertEqual(r["status"],"proved")
                    bounds=_interval(r)
                    _assert_contains(self,bounds,own)
                    old_width=(Q(1,n**(s-1))-Q(1,(n+1)**(s-1)))/(s-1)
                    self.assertLess(bounds[1]-bounds[0],old_width)

    def test_periodic_logarithms_across_phases_and_both_signs(self):
        two=_log_rational(2)
        three=_log_rational(3)
        for coeff,ref in (([1,-1],two),([-1,1],(-two[1],-two[0])),([1,1,-2],three)):
            # eta(1) = log(2); period [1,1,-2] partials at 3m are
            # H_(3m) - H_m, hence converge to log(3) by a Riemann sum.
            for n in [1,2,3,7,8,17,512]:
                with self.subTest(coeff=coeff,n=n):
                    spec=dict(kind=PERIODIC,exponent=1,cutoff=n,coefficients=coeff)
                    r=solve(spec)
                    _assert_contains(self,_interval(r),ref)
                    self.assertEqual(verify(spec,r["certificate"]),"proved")

    def test_nonalternating_period_by_independent_block_and_integral_oracle(self):
        a=[4,-1,-2,-1]
        s,M=2,512
        prefix=sum((Q(a[(k-1)%len(a)],k**s) for k in range(1,M+1)),Q(0))
        # Each block has sum zero, so subtract the last reciprocal power
        # from every value in the block. By the mean-value theorem a block
        # starting at m has aggregate absolute bound
        # (sum |a|) s (p-1) / m^(s+1). Enlarge to all integer starts and
        # bound that sum by the integral from M. This does not use Abel.
        pad=Q(sum(map(abs,a))*(len(a)-1),M**s)
        for n in (2,5,7):
            spec=dict(kind=PERIODIC,exponent=s,cutoff=n,coefficients=a)
            _assert_contains(self,_interval(solve(spec)),(prefix-pad,prefix+pad))

    def test_period_and_cutoff_caps_and_exact_zero(self):
        zero=dict(kind=PERIODIC,exponent=10,cutoff=512,coefficients=[0]*32)
        self.assertEqual(_interval(solve(zero)),(0,0))
        maximum=dict(kind=PERIODIC,exponent=10,cutoff=512,coefficients=([10000,-10000]*16))
        r=solve(maximum)
        self.assertEqual(verify(maximum,r["certificate"]),"proved")
        spec=dict(kind=ZETA,exponent=10,cutoff=512)
        r=solve(spec)
        self.assertEqual(verify(spec,r["certificate"]),"proved")
        self.assertEqual(solve(spec,r["work"]-1)["status"],"open")
        self.assertEqual(solve(spec,r["work"])["status"],"proved")

    def test_promotion_rejects_forged_wrong_scope_or_inexact_receipts(self):
        d=dict(kind=PERIODIC,exponent=2,cutoff=9,coefficients=[1,-1])
        c=solve(d)["certificate"]
        fakes=[]
        for k,v in (("rule","convex_midpoint_trapezoid"),("scope_key","another specification"),
                    ("partial_sum",[1,0]),("tail",[[0,1],[0,1]]),("interval",[[0,1],[10,1]])):
            fakes.append(dict(c,**{k:v}))
        f=deepcopy(c)
        f["partial_sum"]=[2*x for x in f["partial_sum"]]
        fakes.append(f)
        for f in fakes:
            self.assertEqual(verify(d,f),"rejected")
        self.assertEqual(verify(dict(d,cutoff=10),c),"rejected")
        self.assertEqual(verify(d,None),"rejected")

    def test_unsupported_specification_never_returns_a_proof(self):
        d=dict(kind=ZETA,exponent=2,cutoff=4)
        for invalid in (dict(d,exponent=1),dict(d,exponent=2.5),dict(d,cutoff=0),
                        dict(d,cutoff=513),dict(d,cutoff=True),dict(d,kind="other"),
                        dict(d,coefficients=[1,-1]),dict(d,kind=PERIODIC,coefficients=[1,0]),
                        dict(d,kind=PERIODIC,coefficients=[True,-1]),
                        dict(d,kind=PERIODIC,coefficients=[10001,-10001])):
            self.assertEqual(verify(invalid,{}),"rejected")
            with self.assertRaises(ValueError):
                solve(invalid)

    def test_public_command_matches_alias_and_verify(self):
        from frontier.harness import invoke
        spec=dict(kind=PERIODIC,exponent=1,cutoff=32,coefficients=[1,1,-2])
        req=dict(analytic37_spec=spec)
        r=invoke("FRONTIER ANALYTIC SERIES",req)
        self.assertEqual(r,invoke("FRONTIER ANALYTIC ENCLOSURE",req))
        self.assertEqual(invoke("FRONTIER VERIFY",dict(req,certificate=r["certificate"])),
                         {"status":"proved"})
        self.assertEqual(invoke("FRONTIER ANALYTIC SERIES",dict(req,budget=1))["status"],"open")
