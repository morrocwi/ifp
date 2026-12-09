From Coq Require Import QArith List Field.
Import ListNotations.
Open Scope Q_scope.

Definition si_interval := (Q * Q)%type.
Definition si_contains (p : si_interval) (k : Q) : Prop :=
  fst p <= k /\ k <= snd p.
Definition si_ratio (x y : si_interval) : si_interval :=
  (fst y / snd x, snd y / fst x).
Definition si_overlap (x y : si_interval) (k : Q) : Prop :=
  k * fst x <= snd y /\ fst y <= k * snd x.
Definition si_positive (p : si_interval) : Prop :=
  0 < fst p /\ fst p <= snd p.

Lemma si_row_iff (x y : si_interval) (k : Q) :
  si_positive x -> si_positive y -> 0 < k ->
  (si_contains (si_ratio x y) k <-> si_overlap x y k).
Proof.
  destruct x as [a b], y as [c d].
  change ((0 < a /\ a <= b) -> (0 < c /\ c <= d) -> 0 < k ->
    ((c/b <= k /\ k <= d/a) <-> (k*a <= d /\ c <= k*b))).
  intros [Ha Hab] [Hc Hcd] Hk.
  assert (Hb : 0 < b) by (exact (Qlt_le_trans 0 a b Ha Hab)).
  assert (Ha0 : ~ a == 0).
  { intro E. apply (Qlt_not_eq 0 a Ha). symmetry. exact E. }
  assert (Hb0 : ~ b == 0).
  { intro E. apply (Qlt_not_eq 0 b Hb). symmetry. exact E. }
  split.
  - intros [Hlo Hhi]. split.
    + pose proof (proj2 (Qmult_le_r k (d/a) a Ha) Hhi) as H.
      setoid_replace ((d/a)*a) with d in H by (field; exact Ha0).
      exact H.
    + pose proof (proj2 (Qmult_le_r (c/b) k b Hb) Hlo) as H.
      setoid_replace ((c/b)*b) with c in H by (field; exact Hb0).
      exact H.
  - intros [Hhi Hlo]. split.
    + apply Qle_shift_div_r; assumption.
    + apply Qle_shift_div_l; assumption.
Qed.

Definition si_max (a b : Q) := if Qle_bool a b then b else a.
Definition si_min (a b : Q) := if Qle_bool a b then a else b.
Definition si_merge (a b : si_interval) : si_interval :=
  (si_max (fst a) (fst b), si_min (snd a) (snd b)).

Lemma si_max_le (a b k : Q) : si_max a b <= k <-> a <= k /\ b <= k.
Proof.
  unfold si_max. destruct (Qle_bool a b) eqn:E.
  - apply Qle_bool_iff in E. split.
    + intro H. split; [exact (Qle_trans a b k E H)|exact H].
    + intros [_ H]. exact H.
  - assert (Hba : b <= a).
    { apply Qlt_le_weak. apply Qnot_le_lt. intro Hab.
      apply Qle_bool_iff in Hab. rewrite Hab in E. discriminate. }
    split.
    + intro H. split; [exact H|exact (Qle_trans b a k Hba H)].
    + intros [H _]. exact H.
Qed.
Lemma si_le_min (a b k : Q) : k <= si_min a b <-> k <= a /\ k <= b.
Proof.
  unfold si_min. destruct (Qle_bool a b) eqn:E.
  - apply Qle_bool_iff in E. split.
    + intro H. split; [exact H|exact (Qle_trans k a b H E)].
    + intros [H _]. exact H.
  - assert (Hba : b <= a).
    { apply Qlt_le_weak. apply Qnot_le_lt. intro Hab.
      apply Qle_bool_iff in Hab. rewrite Hab in E. discriminate. }
    split.
    + intro H. split; [exact (Qle_trans k b a H Hba)|exact H].
    + intros [_ H]. exact H.
Qed.
Lemma si_merge_iff (a b : si_interval) (k : Q) :
  si_contains (si_merge a b) k <-> si_contains a k /\ si_contains b k.
Proof.
  change ((si_max (fst a) (fst b) <= k /\ k <= si_min (snd a) (snd b)) <->
    ((fst a <= k /\ k <= snd a) /\ (fst b <= k /\ k <= snd b))).
  rewrite si_max_le, si_le_min. tauto.
Qed.

(* For valid positive intervals the endpoint condition has a rational witness. *)
Lemma si_overlap_point (x y : si_interval) (k : Q) :
  si_positive x -> si_positive y -> 0 < k ->
  (si_overlap x y k <-> exists z : Q,
    k * fst x <= z /\ z <= k * snd x /\ fst y <= z /\ z <= snd y).
Proof.
  destruct x as [a b], y as [c d].
  change ((0 < a /\ a <= b) -> (0 < c /\ c <= d) -> 0 < k ->
    ((k*a <= d /\ c <= k*b) <-> exists z : Q,
      k*a <= z /\ z <= k*b /\ c <= z /\ z <= d)).
  intros [Ha Hab] [Hc Hcd] Hk.
  assert (Hkab : k*a <= k*b) by (apply (proj2 (Qmult_le_l a b k Hk)); exact Hab).
  split.
  - intros [Hhi Hlo].
    destruct (Qle_bool (k*a) c) eqn:E.
    + apply Qle_bool_iff in E. exists c.
      split; [exact E|]. split; [exact Hlo|].
      split; [apply Qle_refl|exact Hcd].
    + assert (Hca : c <= k*a).
      { apply Qlt_le_weak. apply Qnot_le_lt. intro Hac.
        apply Qle_bool_iff in Hac. rewrite Hac in E. discriminate. }
      exists (k*a). split; [apply Qle_refl|].
      split; [exact Hkab|]. split; assumption.
  - intros [z [Hz1 [Hz2 [Hz3 Hz4]]]]. split.
    + eapply Qle_trans; [exact Hz1|exact Hz4].
    + eapply Qle_trans; [exact Hz3|exact Hz2].
Qed.

Definition si_row := (si_interval * si_interval)%type.
Definition si_good (r : si_row) := si_positive (fst r) /\ si_positive (snd r).
Definition si_row_bounds (r : si_row) := si_ratio (fst r) (snd r).
Definition si_row_overlap (k : Q) (r : si_row) := si_overlap (fst r) (snd r) k.
Fixpoint si_fold (seed : si_interval) (rs : list si_row) : si_interval :=
  match rs with
  | [] => seed
  | r :: tail => si_fold (si_merge seed (si_row_bounds r)) tail
  end.

Lemma si_fold_iff (rs : list si_row) (seed : si_interval) (k : Q) :
  Forall si_good rs -> 0 < k ->
  (si_contains (si_fold seed rs) k <-> si_contains seed k /\ Forall (si_row_overlap k) rs).
Proof.
  revert seed. induction rs as [|r rs IH]; intros seed Hgood Hk.
  - cbn [si_fold]. split.
    + intro H. split; [exact H|constructor].
    + intros [H _]. exact H.
  - inversion Hgood as [|r' rs' Hr Hrs]; subst.
    cbn [si_fold]. rewrite (IH (si_merge seed (si_row_bounds r)) Hrs Hk).
    rewrite si_merge_iff.
    destruct Hr as [Hx Hy].
    unfold si_row_bounds. rewrite (si_row_iff (fst r) (snd r) k Hx Hy Hk).
    split.
    + intros [[Hs Hr] Hall]. split; [exact Hs|constructor; assumption].
    + intros [Hs Hall]. inversion Hall as [|r0 rs0 Hrow Htail]; subst.
      split; [split; [exact Hs|exact Hrow]|exact Htail].
Qed.

(* A nonempty finite batch: first row supplies the seed, matching Python fit. *)
Theorem si_batch_iff (r : si_row) (rs : list si_row) (k : Q) :
  Forall si_good (r :: rs) -> 0 < k ->
  (si_contains (si_fold (si_row_bounds r) rs) k <->
   Forall (si_row_overlap k) (r :: rs)).
Proof.
  intros Hgood Hk. inversion Hgood as [|r' rs' Hr Hrs]; subst.
  rewrite (si_fold_iff rs (si_row_bounds r) k Hrs Hk).
  destruct Hr as [Hx Hy]. unfold si_row_bounds.
  rewrite (si_row_iff (fst r) (snd r) k Hx Hy Hk).
  split.
  - intros [Hr Hall]. constructor; assumption.
  - intro Hall. inversion Hall as [|r0 rs0 Hrow Htail]; subst.
    split; [exact Hrow|exact Htail].
Qed.

Print Assumptions si_row_iff.
Print Assumptions si_merge_iff.
Print Assumptions si_overlap_point.
Print Assumptions si_fold_iff.
Print Assumptions si_batch_iff.
