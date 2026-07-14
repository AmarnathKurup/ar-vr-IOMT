# model.py
# LSTM Autoencoder for anomaly detection on vital signs (HR, SpO2, Temperature)

import torch
import torch.nn as nn


class LSTMAE(nn.Module):
    def __init__(self, n_features, hidden_size=64, num_layers=1):
        """
        LSTM Autoencoder for time-series anomaly detection.

        Args:
            n_features  : number of input features (3: HR, SpO2, Temp)
            hidden_size : size of LSTM hidden state (increased to 64 for better capacity)
            num_layers  : number of stacked LSTM layers
        """
        super(LSTMAE, self).__init__()

        self.n_features = n_features
        self.hidden_size = hidden_size
        self.num_layers = num_layers

        # Encoder: compresses the sequence into a context vector
        self.encoder = nn.LSTM(
            input_size=n_features,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True
        )

        # Decoder: reconstructs the sequence from the context vector
        self.decoder = nn.LSTM(
            input_size=hidden_size,
            hidden_size=n_features,
            num_layers=num_layers,
            batch_first=True
        )

    def forward(self, x):
        """
        Forward pass.

        Args:
            x: Tensor of shape (batch_size, seq_len, n_features)

        Returns:
            output: Reconstructed tensor of shape (batch_size, seq_len, n_features)
        """
        seq_len = x.size(1)

        # Encode — take the final hidden state
        _, (hidden, cell) = self.encoder(x)
        # hidden shape: (num_layers, batch_size, hidden_size)

        # Repeat the hidden state across all time steps for the decoder input
        # Result shape: (batch_size, seq_len, hidden_size)
        decoder_input = hidden[-1].unsqueeze(1).repeat(1, seq_len, 1)

        # Decode
        output, _ = self.decoder(decoder_input)
        # output shape: (batch_size, seq_len, n_features)

        return output
