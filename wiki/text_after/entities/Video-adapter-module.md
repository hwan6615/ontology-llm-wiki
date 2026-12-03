# Video adapter module

Type: method
Aliases: (none)

## From [[VLAB: Enhancing Video Language Pre-training by Feature Adapting and Blending]]
- A video adapter module is inserted into the transformer blocks of the CLIP visual encoder. (evidence: Feature Adapting subsection)
- The adapter processes global frame features using a temporal transformer and spatial patch features using dynamic convolution. (evidence: Feature Adapting subsection)
- The video adapter is inserted into the last four layers of the CLIP vision transformer with 512 channels. (evidence: Notes section (Adapter Configuration))
