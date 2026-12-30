self.onmessage = ({data: {url, gate}}) => {
  const socket = new WebSocket(url);
  let opened = false;
  socket.onopen = () => { opened = true; };

  // Stay in this task while the parent observes the handshake response.
  Atomics.wait(gate, 0, 0);
  const before = socket.readyState;
  socket.close(1000, 'cancel');
  const after = socket.readyState;
  socket.onclose = () => {
    postMessage({before, after, opened, finalState: socket.readyState});
  };
};
