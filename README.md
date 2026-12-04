# comnet_chatserver_project
Final Project for ECE:3540 

Team Members: Tallen Lawrence & Kaden Leliefeld

This is an implementation of a multi-client server that utilizes QUIC to host new connections and allow connecting clients to enter the conversation. 

Connections will use a project certificate authority that is established on the host and must generate certificates for use with TLS. 

The server will run on the host device as a terminal that allows an administrator to run commands and view diagnostics/moderation messages regarding client messages and interactions. 

New clients will not be able to see the total history the server has. Clients will build a running history of each message they've received since joining the chat. If they disconnect, they will be able to review what messages were displayed before but will not see the messages sent in their absence. 

The hosting server can configure a MOTD/banner that shows when a client has successfully connected to a chat. 
