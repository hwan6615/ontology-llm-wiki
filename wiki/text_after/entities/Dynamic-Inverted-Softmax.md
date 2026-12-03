# Dynamic Inverted Softmax

Type: method
Aliases: (none)

## From [[Cross Modal Retrieval with Querybank Normalisation]]
- It is a novel normalisation method within the QB-Norm framework designed to be robust against suboptimal querybank selection. (evidence: Section 3.2)
- It activates an inverted softmax operation only for nearest neighbour retrievals identified as potential hubs, falling back to unnormalised similarity otherwise. (evidence: Section 3.2)
- The method uses an inverse temperature beta of 20 for most datasets, except CLIP2Video where it is 1.99^-1, and LSMDC in Appendix E where it is 1.26^-1. (evidence: Notes)
