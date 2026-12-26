import {encode as o200} from 'gpt-tokenizer/encoding/o200k_base';
import {encode as cl100} from 'gpt-tokenizer/encoding/cl100k_base';
import {countTokens} from '@anthropic-ai/tokenizer';
import l3 from 'llama3-tokenizer-js';
import mi from 'mistral-tokenizer-js';
export const T={
 o200k:s=>o200(s).length, cl100k:s=>cl100(s).length,
 claude2:s=>countTokens(s), llama3:s=>l3.encode(s,{bos:false,eos:false}).length,
 mistral:s=>mi.encode(s,false,false).length};
