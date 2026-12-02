# What can go wrong

* A track ID lasts only as long as association survives. Rapid motion, small boxes, cropped limbs and overlaps can fragment tracks or cause an ID to follow another person. Summing tracks as unique players is invalid.
* The pitch region is optional. Spectators, officials and coaches may enter the person table. Color similarity estimates jersey groups. Group names A and B have no club or player identity attached.
* Uniform sampling can miss a cut, a sprint or a short occlusion. The cut test uses appearance change and can miss edits. Review the source beside the replay.
* Perspective and camera movement change image speed and spacing. The normalized V1 midfield and V2 goal windows have arbitrary axis scales. Comparing its distance with another run has no physical interpretation.
* A four-landmark fit alone cannot validate scale. Static-mode motion detection relies on a dominant set of stable features. View drift or a poor landmark choice can survive the automated check.
* Spacing describes the visible subset. Coverage counts visibility inside a track's span and says nothing about the time outside that span. A centroid from one visible shirt has little tactical value.
* The small center-matching check and candidate counts do not establish mAP, HOTA, IDF1 or whole-match accuracy. Small-player misses are visible in the overhead demo.
* The packaged app targets a local analyst. Uploads produce persistent results in local_runs until the operator removes them. Long postprocessing tables can consume substantial RAM. Public multi-user serving would require isolation and retention controls.
* Ball detection and possession estimation remain extensions. Team shape and movement alone cannot identify a pass, shot or change of possession.

On the V2 goal-area demo, bounds include sideline staff. Group shapes and spacing use all visible tracked people. The 48-second elevated demo includes a pan toward the stands. See the [ball and tracking audits](field/validation.md).
