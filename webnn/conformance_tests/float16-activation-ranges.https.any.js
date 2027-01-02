// META: title=WebNN float16 activations over the range of their input
// META: global=window
// META: variant=?cpu
// META: variant=?gpu
// META: variant=?npu
// META: script=../resources/utils.js
// META: timeout=long

'use strict';

// https://www.w3.org/TR/webnn/#api-mlgraphbuilder-elu-method
// https://www.w3.org/TR/webnn/#api-mlgraphbuilder-gelu-method
// https://www.w3.org/TR/webnn/#api-mlgraphbuilder-sigmoid-method
// https://www.w3.org/TR/webnn/#api-mlgraphbuilder-softplus-method
// https://www.w3.org/TR/webnn/#api-mlgraphbuilder-tanh-method
//
// Accelerators evaluate these functions by tables or piecewise approximations, which can be good
// around a few inputs and poor elsewhere: near 0, in the tails, or for large inputs. The input is
// every 16th finite float16 value.
//
// A backend may also choose the device by the size of a graph, and use another approximation for two
// operations it recognizes as one function. So every function is also evaluated next to a chain of
// matrix products, in the same graph, and `x * sigmoid(x)` is one of the functions.

const float16Values = [];
for (let bits = 0; bits < 0x7c00; bits += 16) {
  const exponent = bits >> 10;
  const fraction = bits & 0x3ff;
  const magnitude = exponent === 0 ?
      fraction * 2 ** -24 :
      (1024 + fraction) * 2 ** (exponent - 25);
  float16Values.push(magnitude, -magnitude);
}

const sigmoid = x => x < 0 ? Math.exp(x) / (1 + Math.exp(x)) : 1 / (1 + Math.exp(-x));

// x times the distribution function of the normal distribution. The upper tail at |x| is a
// continued fraction from 2 on and a series below, so that no digits cancel.
const gelu = x => {
  const t = Math.abs(x);
  const density = Math.exp(-t * t / 2) / Math.sqrt(2 * Math.PI);
  let tail;
  if (t > 2) {
    let fraction = t;
    for (let k = 200; k > 0; k--) {
      fraction = t + k / fraction;
    }
    tail = density / fraction;
  } else {
    let term = t;
    let sum = t;
    for (let k = 1; k < 60; k++) {
      term *= t * t / (2 * k + 1);
      sum += term;
    }
    tail = 0.5 - density * sum;
  }
  return Math.max(x, 0) - t * tail;
};

const unary = (name, options) => [{
  name,
  arguments: [{input: 'input'}, ...(options ? [{options}] : [])],
  outputs: 'output',
}];

const activations = [
  {name: 'elu', operators: unary('elu'), exact: x => x > 0 ? x : Math.expm1(x)},
  {
    name: 'elu options.alpha=-2.5',
    operators: unary('elu', {alpha: -2.5}),
    exact: x => x > 0 ? x : -2.5 * Math.expm1(x),
  },
  {name: 'gelu', operators: unary('gelu'), exact: gelu},
  {name: 'sigmoid', operators: unary('sigmoid'), exact: sigmoid},
  {
    name: 'softplus',
    operators: unary('softplus'),
    exact: x => Math.max(x, 0) + Math.log1p(Math.exp(-Math.abs(x))),
  },
  {name: 'tanh', operators: unary('tanh'), exact: Math.tanh},
  {
    name: 'input * sigmoid',
    operators: [
      // The helpers declare a graph input where it is used, so two operators cannot share it.
      {name: 'identity', arguments: [{input: 'input'}], outputs: 'x'},
      {name: 'sigmoid', arguments: [{input: 'x'}], outputs: 'factor'},
      {name: 'mul', arguments: [{a: 'x'}, {b: 'factor'}], outputs: 'output'},
    ],
    exact: x => x * sigmoid(x),
  },
];

// 64 products of 256 x 256 matrices of 1/256. Every product is the same matrix, exactly.
const workInput = {data: [1 / 256], descriptor: {shape: [1, 1], dataType: 'float16'}};
const workOperators = [
  {
    name: 'expand',
    arguments: [{input: 'workInput'}, {newShape: [256, 256]}],
    outputs: 'product0',
  },
  ...Array.from({length: 64}, (_, i) => ({
    name: 'matmul',
    arguments: [{a: `product${i}`}, {b: `product${i}`}],
    outputs: `product${i + 1}`,
  })),
  {
    name: 'slice',
    arguments: [{input: 'product64'}, {starts: [0, 0]}, {sizes: [1, 1]}],
    outputs: 'workOutput',
  },
];

const activationTests = [];
for (const {name, operators, exact} of activations) {
  const descriptor = {shape: [float16Values.length], dataType: 'float16'};
  const input = {data: float16Values, descriptor};
  const output = {data: float16Values.map(exact), descriptor};
  activationTests.push({
    name: `${name} float16 range`,
    graph: {inputs: {input}, operators, expectedOutputs: {output}},
  });
  activationTests.push({
    name: `${name} float16 range next to matrix products`,
    graph: {
      inputs: {input, workInput},
      operators: [...operators, ...workOperators],
      expectedOutputs: {output, workOutput: workInput},
    },
  });
}

// The tolerance of the function alone. An error of n ULP in a factor can be 2n ULP in a product.
const getActivationTolerance = graph => {
  const {operators} = graph;
  const end = operators.findIndex(({name}) => name === 'expand');
  const activation = end < 0 ? operators : operators.slice(0, end);
  const tolerances = activation.map(
      operator => getPrecisionTolerance({...graph, operators: [operator]}, {}).value);
  return {metricType: 'ULP', value: tolerances.reduce((sum, value) => 2 * sum + value)};
};

webnn_conformance_test(activationTests, buildAndExecuteGraph, getActivationTolerance);
