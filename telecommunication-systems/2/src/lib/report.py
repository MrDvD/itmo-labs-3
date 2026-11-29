from typing import Dict, Any

class ReportFiller:
    @staticmethod
    def encode_message(
        context: Dict[str, Any],
        message: str,
        encoding_table: Dict[str, str],
        key: str
    ) -> Dict[str, Any]:
        encoding_message = {
            'initial_message': message,
            'hex_list': list(),
            'binary_list': list(),
            'length': 0,
        }
        for c in message:
            if c in encoding_table:
                encoding_message['hex_list'].append(encoding_table[c])
                encoding_message['binary_list'] += list(bin(int(encoding_table[c], 16))[2:].zfill(8))
            else:
                raise ValueError(f"Character '{c}' not found in encoding table.")
        encoding_message['hex'] = ' '.join(encoding_message['hex_list'])
        binary_list = encoding_message['binary_list']
        binary_bytes = [''.join(binary_list[i:i+4]) for i in range(0, len(binary_list), 4)]
        encoding_message['binary'] = ' '.join(binary_bytes)
        encoding_message['length'] = len(message)

        new_context = context.copy()
        new_context[key] = encoding_message
        return new_context