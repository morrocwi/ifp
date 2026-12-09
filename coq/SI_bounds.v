From Coq Require Import QArith.
Open Scope Q_scope.

(* A necessary and sufficient membership check for intersected scalar bounds.
   Does not prove the Python implementation or measurement provenance. *)
Theorem intersection_membership (a b c d x : Q) :
  a <= x -> x <= b -> c <= x -> x <= d ->
  (a <= x /\ c <= x) /\ (x <= b /\ x <= d).
Proof. intros; repeat split; assumption. Qed.

Theorem disjoint_bounds_no_scale (a b c d x : Q) :
  b < c -> a <= x -> x <= b -> c <= x -> x <= d -> False.
Proof.
  intros Hgap _ Hxb Hcx _.
  apply (Qlt_not_le _ _ Hgap).
  eapply Qle_trans; eassumption.
Qed.
Print Assumptions intersection_membership.
Print Assumptions disjoint_bounds_no_scale.
