require ["variables", "envelope", "reject", "editheader"];
if string :is "${env.authenticated_as}" "" {
  if address :domain :is "from" [OURS] { reject "550 5.7.1 Sign in to use this address."; stop; }
  # Nobody brings along what was checked elsewhere. The engine writes its own result afterwards.
  deleteheader "Authentication-Results";
  deleteheader "Received-SPF";
} elsif not address :all :comparator "i;unicode-casemap" :is "from" "${envelope.from}" { reject "550 5.7.1 The visible sender has to be your own address."; }
