(* IEC 61131-3, display only. Map a fresh telemetry heartbeat to SampleRx.
   Simulated diagnostics only. This block must never drive motion or safety logic. *)
FUNCTION_BLOCK ForgeMonitor
VAR_INPUT
  SampleRx : BOOL;
  Simulated : BOOL;
  Contact : BOOL;
  DepthMm : REAL;
  AxialN : REAL;
  SideN : REAL;
  HoldVerdict : BOOL;
  CycleStart : BOOL;
END_VAR
VAR_OUTPUT
  Stale : BOOL;
  Attention : BOOL;
  ContactBeforeSeat : BOOL;
END_VAR
VAR
  Timeout : TON;
END_VAR
Timeout(IN := NOT SampleRx, PT := T#500ms);
Stale := Timeout.Q OR NOT Simulated;
IF CycleStart THEN
    Attention := FALSE;
END_IF;
ContactBeforeSeat := Contact AND (DepthMm < 15.5);
IF Stale OR HoldVerdict OR (AxialN >= 26.0) OR (ABS(SideN) >= 6.0) THEN
    Attention := TRUE;
END_IF;
END_FUNCTION_BLOCK
