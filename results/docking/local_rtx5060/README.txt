docking_scores.csv
------------------
pose_rmsd_*_A are ligand CA RMSD between the top-1 model and models 2-10,
computed in the receptor frame without superposition. They measure how far
apart the top ten docked poses are.

They are NOT HDOCK's own 'REMARK RMSD' field in model_*.pdb, which is the
ligand's displacement from its input coordinates and says nothing about
pose convergence.

top_confidence = 1 / (1 + exp(0.02 * (top_score + 150))), HDOCK's formula.
The docking score is in arbitrary units and is not a free energy.
