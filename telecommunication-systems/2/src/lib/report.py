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

    @staticmethod
    def measure_min_bandwidth(context: Dict[str, Any]) -> Dict[str, Any]:
        zeroed_result = {
            'lower_harmonic': 0,
            'upper_harmonic': 0,
            'bandwidth': 0,
        }

        new_context = context.copy()
        new_context['min_bandwidth'] = {
            'nrz': zeroed_result.copy(),
            'rz': zeroed_result.copy(),
            'm2': zeroed_result.copy(),
            '4b5b': zeroed_result.copy(),
            'scrambled': zeroed_result.copy(),
        }
        return new_context

    @staticmethod
    def measure_max_levels(context: Dict[str, Any]) -> Dict[str, Any]:
        zeroed_result = {
            'noise_level': 0,
            'desync_level': 0,
            'attenuation_level': 0,
        }
        
        new_context = context.copy()
        new_context['max_levels'] = {
            'nrz': zeroed_result.copy(),
            'rz': zeroed_result.copy(),
            'm2': zeroed_result.copy(),
            '4b5b': zeroed_result.copy(),
            'scrambled': zeroed_result.copy(),
        }
        return new_context

    @staticmethod
    def calculate_real_channel_levels(context: Dict[str, Any]) -> Dict[str, Any]:
        new_context = context.copy()
        new_context['real_channel_levels'] = {
            'noise_level': 0,
            'desync_level': 0,
            'threshold_voltage': 0,
        }
        return new_context

    @staticmethod
    def measure_real_bandwidth(context: Dict[str, Any]) -> Dict[str, Any]:
        zeroed_result = {
            'min': 0,
            'max': 0,
            'bandwidth': 0,
        }
        
        new_context = context.copy()
        new_context['real_channel_bandwidth'] = {
            'nrz': zeroed_result.copy(),
            'rz': zeroed_result.copy(),
            'm2': zeroed_result.copy(),
            '4b5b': zeroed_result.copy(),
            'scrambled': zeroed_result.copy(),
        }
        return new_context