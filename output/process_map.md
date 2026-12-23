```mermaid
flowchart TD
    start([Start])
    finish([End])
    a0["SUBMITTED by EMPLOYEE<br/>9,139"]
    a1["APPROVED by ADMINISTRATION<br/>8,184"]
    a2["FINAL_APPROVED by SUPERVISOR<br/>7,903"]
    a3["Payment Handled<br/>7,903"]
    a4["Request Payment<br/>7,896"]
    a5["APPROVED by BUDGET OWNER<br/>2,816"]
    a6["REJECTED by EMPLOYEE<br/>1,204"]:::rejected
    a7["REJECTED by ADMINISTRATION<br/>948"]:::rejected
    a8["REJECTED by SUPERVISOR<br/>222"]:::rejected
    a9["SAVED by EMPLOYEE<br/>100"]
    a10["REJECTED by BUDGET OWNER<br/>59"]:::rejected
    a0 -->|8,184| a1
    start -->|8,160| a0
    a3 -->|7,903| finish
    a2 -->|7,896| a4
    a4 -->|7,896| a3
    a1 -->|5,119| a2
    a1 -->|2,816| a5
    a5 -->|2,784| a2
    a6 -->|956| a0
    a0 -->|948| a7
    a7 -->|924| a6
    a6 -->|248| finish
    a8 -->|216| a6
    a1 -->|190| a8
    start -->|100| a9
    a9 -->|100| finish
    a1 -->|59| a10
    a10 -->|58| a6
    classDef rejected fill:#fde2e1,stroke:#c0392b,color:#000
```
