require ["variables", "envelope", "reject"];
if allof(string :is "${env.authenticated_as}" "", envelope :domain :is "from" [OURS]) { reject "550 5.7.1 Sign in to use this address."; stop; }
if envelope :domain :is "to" [INNER] {
  if string :is "${env.authenticated_as}" "" { reject "550 5.7.1 This address is private."; stop; }
} elsif envelope :domain :is "from" [INNER] {
  if not envelope :domain :is "to" [OURS] { reject "550 5.7.1 A private address cannot write to the outside."; stop; }
}
